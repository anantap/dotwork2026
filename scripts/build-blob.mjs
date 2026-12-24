// Bundles the three Vercel Blob calls api/gram.mjs uses into api/_blob.mjs, since the site deploys without node_modules.
//   npm run build:blob   (only after updating @vercel/blob)
import { build } from 'esbuild';
await build({ stdin: { contents: "export { put, del, list } from '@vercel/blob';", resolveDir: process.cwd() }, outfile: 'api/_blob.mjs', bundle: true, minify: true, platform: 'node', format: 'esm', target: 'node20',
  banner: { js: "// @vercel/blob, bundled by scripts/build-blob.mjs\nimport{createRequire as __cr}from'node:module';const require=__cr(import.meta.url);" } });
