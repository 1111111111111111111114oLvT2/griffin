export class NetworkBlockedException extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'NetworkBlockedException';
  }
}
