export class WalletException extends Error {
    constructor(message: string) {
        super(message);
        this.name = "WalletException";
    }
}