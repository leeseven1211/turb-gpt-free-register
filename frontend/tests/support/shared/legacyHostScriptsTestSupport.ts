import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { runInNewContext, type Context } from 'node:vm';

function readSharedScript(name: string) {
  return readFileSync(resolve(process.cwd(), '../webui/static/js/shared', name), 'utf8');
}

/** 按真实模板清单读取经典公共宿主脚本，仅供第 5 步收口前的宿主兼容测试使用。 */
export function readCommonHostSources() {
  const template = readFileSync(resolve('../webui/templates/partials/scripts.html'), 'utf8');
  const files = [...template.matchAll(/filename='(js\/shared\/common(?:\/[^']+)?\.js)'/g)].map(
    (match) => match[1],
  );
  if (!files.length || files.at(-1) !== 'js/shared/common.js') {
    throw new Error('模板缺少完整的公共宿主加载清单');
  }
  return files.map((file) => ({ file, source: readFileSync(resolve('../webui/static', file), 'utf8') }));
}

export function runSharedHostScript(name: 'account-query.js' | 'common.js', sandbox: Context) {
  runInNewContext(readSharedScript('account-filter-metadata.js'), sandbox, {
    filename: 'account-filter-metadata.js',
  });
  if (name === 'common.js') {
    for (const { file, source } of readCommonHostSources()) {
      runInNewContext(source, sandbox, { filename: file });
    }
  } else {
    runInNewContext(readSharedScript(name), sandbox, { filename: name });
  }
}
