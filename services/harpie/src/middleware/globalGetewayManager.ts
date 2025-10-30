import axios from 'axios';
import {
  NetworkBlockedException,
  restoreGlobalFetch,
  setupGlobalFetchInterceptor,
} from './gatewayFetchInterceptor';
import { GatewayException } from '../exceptions/GatewayException';
import eConfig from '../configs/eConfig';

interface GatewayConfig {
  gatewayUrl: string;
  proxyType: 'tor' | 'mullvad';
  enabled: boolean;
  killSwitchEnabled: boolean;
  timeout?: number;
  healthCheckInterval?: number;
  maxConsecutiveFailures?: number;
}

interface HealthStatus {
  isHealthy: boolean;
  lastCheck: Date;
  error?: string;
  consecutiveFailures: number;
  totalRequests: number;
  successfulRequests: number;
}

export class UniversalGatewayManager {
  private static instance: UniversalGatewayManager;
  private config: GatewayConfig;
  private originalAxios: any = {};
  private healthStatus: HealthStatus;
  private healthCheckTimer?: NodeJS.Timeout;
  private isBlocked: boolean = false;

  private constructor() {
    const gatewayUrl =
      eConfig.env.gateway_url ||
      process.env.GATEWAY_URL ||
      'http://gateway.railway.internal:3000/proxy';

    this.config = {
      gatewayUrl,
      proxyType: 'mullvad',
      enabled: false,
      killSwitchEnabled: eConfig.env.kill_switch,
      timeout: 80000,
      healthCheckInterval: eConfig.env.health_check_interval,
      maxConsecutiveFailures: eConfig.env.max_consecutive_failures,
    };

    this.healthStatus = {
      isHealthy: false,
      lastCheck: new Date(),
      consecutiveFailures: 0,
      totalRequests: 0,
      successfulRequests: 0,
    };

    this.originalAxios = {
      request: axios.request.bind(axios),
      get: axios.get.bind(axios),
      post: axios.post.bind(axios),
    };
  }

  public static getInstance(): UniversalGatewayManager {
    if (!UniversalGatewayManager.instance) {
      UniversalGatewayManager.instance = new UniversalGatewayManager();
    }
    return UniversalGatewayManager.instance;
  }

  public configure(config: Partial<GatewayConfig>): void {
    this.config = { ...this.config, ...config };
  }

  public async enable(): Promise<void> {
    const healthCheck = await this.performHealthCheck();

    if (!healthCheck.success && this.config.killSwitchEnabled) {
      throw new NetworkBlockedException(
        `CONEXÃO BLOQUEADA: Gateway não funciona! Tentando conectar em: ${this.config.gatewayUrl}. Error: ${healthCheck.error}. Ativação BLOQUEADA.`,
      );
    }

    this.config.enabled = true;
    this.isBlocked = false;

    this.setupAxiosInterceptors();
    setupGlobalFetchInterceptor(
      this.config.gatewayUrl,
      this.config.proxyType,
      this.config.killSwitchEnabled,
      () => this.onGatewayFailure(),
    );

    this.startHealthMonitoring();
  }

  public disable(): void {
    this.config.enabled = false;
    this.isBlocked = false;
    this.stopHealthMonitoring();
    this.restoreAxios();
    restoreGlobalFetch();
  }

  public setKillSwitch(enabled: boolean): void {
    this.config.killSwitchEnabled = enabled;
    if (this.config.enabled) {
      this.disable();
      this.enable();
    }
  }

  public async setProxyType(proxyType: 'tor' | 'mullvad'): Promise<void> {
    const wasEnabled = this.config.enabled;
    if (wasEnabled) this.disable();
    this.config.proxyType = proxyType;
    if (wasEnabled) await this.enable();
  }

  private onGatewayFailure(): void {
    this.healthStatus.consecutiveFailures++;

    if (
      this.healthStatus.consecutiveFailures >=
      (this.config.maxConsecutiveFailures || 3)
    ) {
      this.isBlocked = true;
    }
  }

  public async performHealthCheck(): Promise<{
    success: boolean;
    ip?: string;
    error?: string;
  }> {
    try {
      const result = await this.makeDirectGatewayRequest(
        'https://api.iplocation.net/?cmd=get-ip',
        'GET',
      );

      const ipData = JSON.parse(result.body);

      this.healthStatus = {
        ...this.healthStatus,
        isHealthy: true,
        lastCheck: new Date(),
        consecutiveFailures: 0,
        successfulRequests: this.healthStatus.successfulRequests + 1,
      };

      return { success: true, ip: ipData.ip };
    } catch (error: any) {
      this.healthStatus = {
        ...this.healthStatus,
        isHealthy: false,
        lastCheck: new Date(),
        consecutiveFailures: this.healthStatus.consecutiveFailures + 1,
        error: error.message,
      };

      return { success: false, error: error.message };
    } finally {
      this.healthStatus.totalRequests++;
    }
  }

  public getDetailedStats(): {
    config: GatewayConfig;
    health: HealthStatus;
    status: string;
    blocked: boolean;
  } {
    const successRate =
      this.healthStatus.totalRequests > 0
        ? (
            (this.healthStatus.successfulRequests /
              this.healthStatus.totalRequests) *
            100
          ).toFixed(1)
        : '0';

    return {
      config: this.config,
      health: this.healthStatus,
      status: this.config.enabled
        ? this.isBlocked
          ? 'BLOQUEADO'
          : 'ATIVO'
        : 'INATIVO',
      blocked: this.isBlocked,
    };
  }

  private startHealthMonitoring(): void {
    if (this.healthCheckTimer) clearInterval(this.healthCheckTimer);

    this.healthCheckTimer = setInterval(async () => {
      if (!this.config.enabled) return;

      const result = await this.performHealthCheck();

      if (result.success) {
        if (this.isBlocked) {
          this.isBlocked = false;
        }
        this.healthStatus.consecutiveFailures = 0;
      } else {
        this.healthStatus.consecutiveFailures++;
        if (
          this.healthStatus.consecutiveFailures >=
          (this.config.maxConsecutiveFailures || 3)
        ) {
          if (!this.isBlocked && this.config.killSwitchEnabled) {
            this.isBlocked = true;
          }
        }
      }
    }, this.config.healthCheckInterval || 30000);
  }

  private stopHealthMonitoring(): void {
    if (this.healthCheckTimer) {
      clearInterval(this.healthCheckTimer);
      this.healthCheckTimer = undefined;
    }
  }

  private async makeDirectGatewayRequest(
    url: string,
    method: string,
    headers?: any,
    body?: any,
  ): Promise<any> {
    const payload = {
      url,
      method: method.toUpperCase(),
      proxy_type: this.config.proxyType,
      headers: { 'User-Agent': 'Mozilla/5.0', ...headers },
      body: body
        ? typeof body === 'string'
          ? body
          : JSON.stringify(body)
        : undefined,
    };

    const response = await this.originalAxios.post(
      this.config.gatewayUrl,
      payload,
      {
        timeout: this.config.timeout,
        headers: { 'Content-Type': 'application/json' },
      },
    );

    if (!response.data || response.data.status !== 200) {
      throw new GatewayException(
        `Gateway returned status ${response.data?.status || 'unknown'}`,
        response.data?.status,
        response.data,
      );
    }

    return response.data;
  }

  private async makeGatewayRequest(
    url: string,
    method: string,
    headers?: any,
    body?: any,
  ): Promise<any> {
    if (this.isBlocked && this.config.killSwitchEnabled) {
      throw new NetworkBlockedException(
        `Sistema bloqueado devido a falhas no gateway. Consecutivas: ${this.healthStatus.consecutiveFailures}`,
      );
    }

    try {
      const result = await this.makeDirectGatewayRequest(
        url,
        method,
        headers,
        body,
      );

      this.healthStatus.consecutiveFailures = 0;
      this.healthStatus.successfulRequests++;

      return result;
    } catch (error) {
      this.onGatewayFailure();
      throw error;
    } finally {
      this.healthStatus.totalRequests++;
    }
  }

  private setupAxiosInterceptors(): void {
    axios.request = async (config: any): Promise<any> => {
      if (!this.config.enabled) return this.originalAxios.request(config);

      const url = config.url?.startsWith('http')
        ? config.url
        : `${config.baseURL || ''}${config.url || ''}`;

      if (this.shouldSkipGateway(url))
        return this.originalAxios.request(config);

      try {
        const gatewayResponse = await this.makeGatewayRequest(
          url,
          config.method || 'GET',
          config.headers,
          config.data,
        );

        return {
          data: this.parseResponseBody(
            gatewayResponse.body,
            config.headers?.['Content-Type'],
          ),
          status: gatewayResponse.status,
          statusText: 'OK',
          headers: gatewayResponse.headers,
          config,
        };
      } catch (err: any) {
        if (err instanceof NetworkBlockedException) throw err;
        if (err instanceof GatewayException) throw err;
        throw new GatewayException(`Gateway axios error: ${err.message}`);
      }
    };

    axios.get = async (url: string, config?: any) =>
      axios.request({ method: 'GET', url, ...config });
    axios.post = async (url: string, data?: any, config?: any) =>
      axios.request({ method: 'POST', url, data, ...config });
  }

  private restoreAxios(): void {
    axios.request = this.originalAxios.request;
    axios.get = this.originalAxios.get;
    axios.post = this.originalAxios.post;
  }

  private shouldSkipGateway(url: string): boolean {
    return (
      /localhost|127\.0\.0\.1|0\.0\.0\.0/.test(url) ||
      url.includes(this.config.gatewayUrl)
    );
  }

  private parseResponseBody(body: string, contentType?: string): any {
    try {
      if (!body) return null;
      if (
        contentType?.includes('json') ||
        body.trim().startsWith('{') ||
        body.trim().startsWith('[')
      ) {
        return JSON.parse(body);
      }
      return body;
    } catch {
      return body;
    }
  }

  public async testConnection(): Promise<{
    success: boolean;
    ip?: string;
    error?: string;
  }> {
    return this.performHealthCheck();
  }
}

export const UniversalGateway = UniversalGatewayManager.getInstance();
