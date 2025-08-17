export class SolanaException extends Error {
    constructor(message: string) {
        super(message);
        this.name = "SolanaException";
    }
}