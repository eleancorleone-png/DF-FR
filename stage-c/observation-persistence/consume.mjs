// One independent local-process consumer. No server, browser, Site or identity claims.
import {execFileSync} from 'node:child_process';
import {readLocalCObservation} from './c_readview.mjs';
import {fileURLToPath} from 'node:url';
const p=fileURLToPath(new URL('./receiver.py',import.meta.url));
const [db,disconnect]=process.argv.slice(2);
if(!db||disconnect&&disconnect!=='--disconnect')process.exit(2);
const v=await readLocalCObservation(()=>JSON.parse(execFileSync('python',['-B',p,'view',db,...(disconnect?[disconnect]:[])],{encoding:'utf8',timeout:10000})));
console.log(JSON.stringify(v));
