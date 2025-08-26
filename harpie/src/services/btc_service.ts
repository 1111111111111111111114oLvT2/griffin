import axios from 'axios';
import * as bitcoin from 'bitcoinjs-lib';
import ECPairFactory from 'ecpair';
import * as ecc from 'tiny-secp256k1';
import { BtcException } from '../exceptions/BtcException';
import { BtcWallet } from '@okxweb3/coin-bitcoin';

interface UTXO {
  txid: string;
  vout: number;
  value: number;
  address: string;
}

const ECPair = ECPairFactory(ecc);

export class BtcService {
  private wallet: BtcWallet;

  constructor() {
    this.wallet = new BtcWallet();
  }

  private async fetchUTXOs(address: string): Promise<UTXO[]> {
    try {
      const res = await axios.get(
        `https://blockstream.info/api/address/${address}/utxo`,
      );
      return res.data.map((utxo: any) => ({
        txid: utxo.txid,
        vout: utxo.vout,
        value: utxo.value,
        address,
      }));
    } catch (err: any) {
      throw new BtcException(`Erro ao buscar UTXOs: ${err.message}`);
    }
  }

  public async getBalance(privateKeyWIF: string): Promise<number> {
    try {
      const keyPair = ECPair.fromWIF(privateKeyWIF, bitcoin.networks.bitcoin);
      const { address } = bitcoin.payments.p2pkh({ pubkey: keyPair.publicKey });
      if (!address) throw new Error('Não foi possível gerar o endereço BTC');

      const res = await axios.get(
        `https://blockstream.info/api/address/${address}`,
      );
      const balanceSats =
        res.data.chain_stats.funded_txo_sum -
        res.data.chain_stats.spent_txo_sum;

      return balanceSats / 1e8;
    } catch (err: any) {
      throw new BtcException(`Erro ao consultar saldo BTC: ${err.message}`);
    }
  }

  public getWalletFromPrivateKey(privateKeyWIF: string): {
    address: string;
    publicKey: string;
  } {
    try {
      const keyPair = ECPair.fromWIF(privateKeyWIF, bitcoin.networks.bitcoin);

      const { address } = bitcoin.payments.p2pkh({
        pubkey: keyPair.publicKey,
        network: bitcoin.networks.bitcoin,
      });

      if (!address) {
        throw new Error('Não foi possível derivar endereço BTC');
      }

      return {
        address,
        publicKey: keyPair.publicKey.toString('hex'),
      };
    } catch (err: any) {
      throw new BtcException(`Chave privada inválida: ${err.message}`);
    }
  }

  public async send(
    privateKeyWIF: string,
    toAddress: string,
    amountSats: number,
    feePerByte: number,
  ) {
    try {
      const keyPair = ECPair.fromWIF(privateKeyWIF, bitcoin.networks.bitcoin);
      const { address: fromAddress } = bitcoin.payments.p2pkh({
        pubkey: keyPair.publicKey,
      });
      if (!fromAddress)
        throw new Error('Não foi possível gerar o endereço BTC');

      const utxos = await this.fetchUTXOs(fromAddress);
      if (!utxos.length) throw new Error('Sem UTXOs disponíveis');

      let inputSum = 0;
      const selectedUTXOs: UTXO[] = [];
      for (const utxo of utxos) {
        selectedUTXOs.push(utxo);
        inputSum += utxo.value;
        if (inputSum >= amountSats + 1000) break; // buffer aproximado para fee
      }
      if (inputSum < amountSats) throw new Error('Saldo insuficiente');

      const psbt = new bitcoin.Psbt({ network: bitcoin.networks.bitcoin });

      for (const utxo of selectedUTXOs) {
        const rawTx = await axios.get(
          `https://blockstream.info/api/tx/${utxo.txid}/hex`,
        );
        psbt.addInput({
          hash: utxo.txid,
          index: utxo.vout,
          nonWitnessUtxo: Buffer.from(rawTx.data, 'hex'),
        });
      }

      psbt.addOutput({ address: toAddress, value: amountSats });

      const estimatedSize = 10 + selectedUTXOs.length * 148 + 2 * 34;
      const fee = feePerByte * estimatedSize;
      const change = inputSum - amountSats - fee;

      if (change > 0) {
        psbt.addOutput({ address: fromAddress, value: change });
      }

      selectedUTXOs.forEach((_, idx) => psbt.signInput(idx, keyPair));
      psbt.finalizeAllInputs();

      const txHex = psbt.extractTransaction().toHex();

      const res = await axios.post('https://blockstream.info/api/tx', txHex, {
        headers: { 'Content-Type': 'text/plain' },
      });

      return res.data;
    } catch (err: any) {
      throw new BtcException(`Erro ao enviar BTC: ${err.message}`);
    }
  }

  public generateWallet(): {
    privateKeyWIF: string;
    publicKey: string;
    address: string;
  } {
    try {
      const keyPair = ECPair.makeRandom({ network: bitcoin.networks.bitcoin });

      const { address } = bitcoin.payments.p2pkh({
        pubkey: keyPair.publicKey,
        network: bitcoin.networks.bitcoin,
      });

      if (!address) {
        throw new Error('Não foi possível gerar endereço BTC');
      }

      return {
        privateKeyWIF: keyPair.toWIF(),
        publicKey: keyPair.publicKey.toString('hex'),
        address,
      };
    } catch (err: any) {
      throw new BtcException(`Erro ao gerar wallet BTC: ${err.message}`);
    }
  }
}
