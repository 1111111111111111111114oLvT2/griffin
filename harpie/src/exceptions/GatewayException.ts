export class GatewayException extends Error {
  public code?: number;
  public data?: any;

  constructor(message: string, code?: number, data?: any) {
    super(message);
    this.name = 'GatewayException';
    this.code = code;
    this.data = data;
  }
}
