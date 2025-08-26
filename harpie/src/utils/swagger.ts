import swaggerJSDoc from 'swagger-jsdoc';
import swaggerUi from 'swagger-ui-express';
import YAML from 'yamljs';

const btcDocs = YAML.load(__dirname + '/../docs/btcDocs.yaml');
const solanaDocs = YAML.load(__dirname + '/../docs/solanaDocs.yaml');
const usdtDocs = YAML.load(__dirname + '/../docs/usdtDocs.yaml');
const suiDocs = YAML.load(__dirname + '/../docs/suiDocs.yaml');

const options = {
  definition: {
    openapi: '3.0.0',
    info: {
      title: 'Harpie',
      version: '1.0.0',
      description: 'The harpie documentation',
    },
    paths: {
      ...btcDocs.paths,
      ...solanaDocs.paths,
      ...usdtDocs.paths,
      ...suiDocs.paths,
    },
    components: {
      schemas: {
        ...btcDocs.components.schemas,
        ...solanaDocs.components.schemas,
        ...usdtDocs.components.schemas,
        ...suiDocs.components.schemas,
      },
    },
  },
  apis: ['src/router/*.ts'],
};

const swaggerSpec = swaggerJSDoc(options);

export { swaggerUi, swaggerSpec };
