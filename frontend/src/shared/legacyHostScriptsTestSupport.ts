import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {runInNewContext, type Context} from 'node:vm';

/** 按真实模板清单读取经典宿主脚本，VM 调用方须逐份在同一上下文执行。 */
export function readCommonHostSources() {
  const template = readFileSync(resolve('../webui/templates/partials/scripts.html'), 'utf8');
  const files = [...template.matchAll(/filename='(js\/shared\/common(?:\/[^']+)?\.js)'/g)]
    .map(match => match[1]);
  if (!files.length || files.at(-1) !== 'js/shared/common.js') {
    throw new Error('模板缺少完整的公共宿主加载清单');
  }
  return files.map(file => ({file, source: readFileSync(resolve('../webui/static', file), 'utf8')}));
}

export function readAccountHostSources() {
  const template = readFileSync(resolve('../webui/templates/partials/scripts.html'), 'utf8');
  const files = [...template.matchAll(/filename='(js\/pages\/accounts\/(?:legacy\/[^']+|page)\.js)'/g)]
    .map(match => match[1]);
  if (!files.length || files.at(-1) !== 'js/pages/accounts/page.js') {
    throw new Error('模板缺少完整的账号宿主加载清单');
  }
  return files.map(file => ({file, source: readFileSync(resolve('../webui/static', file), 'utf8')}));
}

export function runAccountHostScripts(sandbox: Context) {
  for (const {file, source} of readAccountHostSources()) runInNewContext(source, sandbox, {filename: file});
}

export function accountHostSource() {
  return readAccountHostSources().map(({source}) => source).join('\n');
}

export function accountHelperSource(name: string) {
  const entry = readAccountHostSources().find(({file}) => file === `js/pages/accounts/legacy/${name}`);
  if (!entry) throw new Error(`模板缺少账号助手 ${name}`);
  return entry.source;
}
