import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {runInNewContext,type Context} from 'node:vm';
import {readCommonHostSources} from './legacyHostScriptsTestSupport';

function runSharedScript(name:string,sandbox:Context) {
  const source=readFileSync(resolve(process.cwd(),'../webui/static/js/shared',name),'utf8');
  runInNewContext(source,sandbox,{filename:name});
}

export function runAccountScript(name:'account-query.js'|'common.js',sandbox:Context) {
  runSharedScript('account-filter-metadata.js',sandbox);
  if (name === 'common.js') {
    for (const {file, source} of readCommonHostSources()) runInNewContext(source,sandbox,{filename:file});
  } else runSharedScript(name,sandbox);
}

export function legacyFacetLabel(): (group:string,value:string)=>string {
  const sandbox:Context={
    document:{querySelector:()=>null,querySelectorAll:()=>[],getElementById:()=>null,addEventListener:()=>{},body:{}},
    window:{addEventListener:()=>{},setTimeout:()=>0},MutationObserver:class{observe(){}},
    setInterval:()=>0,clearInterval:()=>{},console,
  };
  runAccountScript('common.js',sandbox);
  return sandbox.facetLabel;
}
