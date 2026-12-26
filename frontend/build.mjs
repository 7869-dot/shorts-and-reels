import {mkdirSync,copyFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const api=(process.env.RENDER_API_URL||'').replace(/\/$/,'');
if(api&&!/^https:\/\/[a-z0-9-]+\.onrender\.com$/.test(api))throw Error('Set RENDER_API_URL to https://your-service.onrender.com');
mkdirSync('dist/assets',{recursive:true});
for(const path of ['index.html','assets/desk.js','assets/desk.css'])copyFileSync(path,'dist/'+path);
writeFileSync('dist/assets/config.js','window.VIEWS_API='+JSON.stringify(api||null)+';');
