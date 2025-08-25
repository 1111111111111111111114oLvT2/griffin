import { app } from "../server";
import { UniversalGateway } from "./globalGetewayManager";

app.use((req, res, next) => {
  const stats = UniversalGateway.getDetailedStats();
  if (stats.blocked) {
    return res.status(503).json({
      error: 'Gateway instável ou offline. Operação bloqueada.',
    });
  }
  next();
});