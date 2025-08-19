let originalFetch: typeof fetch;

export class NetworkBlockedException extends Error {
  constructor(reason: string) {
    super(`CONEXÃO BLOQUEADA: ${reason}`);
    this.name = 'NetworkBlockedException';
  }
}

export function setupGlobalFetchInterceptor(
  gatewayUrl: string,
  proxyType: string,
  killSwitchEnabled: boolean = true,
  onGatewayFailure?: () => void,
) {
  if (!originalFetch) {
    originalFetch = globalThis.fetch;
  }

  globalThis.fetch = async (
    input: RequestInfo | URL,
    init?: RequestInit,
  ): Promise<Response> => {
    const url = typeof input === 'string' ? input : input.toString();

    if (
      url.includes('localhost') ||
      url.includes('127.0.0.1') ||
      url.includes(gatewayUrl)
    ) {
      return originalFetch(input, init);
    }

    try {
      const gatewayPayload = {
        url: url,
        method: init?.method || 'GET',
        proxy_type: proxyType,
        headers: init?.headers || {},
        body: init?.body || undefined,
      };

      const gatewayResponse = await originalFetch(gatewayUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(gatewayPayload),
      });

      const proxyResult = await gatewayResponse.json();

      if (proxyResult.status !== 200) {
        throw new Error(`Gateway returned status ${proxyResult.status}`);
      }

      return new Response(proxyResult.body, {
        status: proxyResult.status,
        statusText: 'OK',
        headers: new Headers(proxyResult.headers),
      });
    } catch (error: any) {
      if (killSwitchEnabled) {
        if (onGatewayFailure) onGatewayFailure();
        throw new NetworkBlockedException(
          `Gateway falhou para ${url}. Kill switch ativo - conexão bloqueada.`,
        );
      }

      return originalFetch(input, init);
    }
  };
}

export function restoreGlobalFetch() {
  if (originalFetch) {
    globalThis.fetch = originalFetch;
  }
}
