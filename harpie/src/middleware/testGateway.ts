import { UniversalGateway } from "./globalGetewayManager";

export async function testGateway() {
  const test = await UniversalGateway.testConnection();
  if (test.success) {
    console.log('Gateway funcionando! IP atual:', test.ip);
  } else {
    console.error('Erro no gateway:', test.error);
  }
}