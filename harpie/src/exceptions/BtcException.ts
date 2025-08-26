export class BtcException extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'BtcException';
  }
}
