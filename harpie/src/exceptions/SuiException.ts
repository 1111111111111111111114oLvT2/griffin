export class SuiException extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'SuiException';
  }
}
