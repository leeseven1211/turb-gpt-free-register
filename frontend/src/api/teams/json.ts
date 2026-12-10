const TEAM_ID_FIELDS = new Set([
  'id',
  'team_id',
  'existing_team_id',
  'existing_join_request_id',
  'already_bound_team_id',
  'account_id',
  'manager_account_id',
  'checked_by_account_id',
  'probe_id',
  'invitation_id',
  'member_id',
  'join_request_id',
  'selection_id',
  'task_id',
  'run_id',
  'latest_task_id',
  'latest_run_id',
  'last_sync_task_id',
  'last_sync_run_id',
  'batch_id',
]);

const TEAM_ID_ARRAY_FIELDS = new Set([
  'team_ids',
  'account_ids',
  'invitation_ids',
  'member_ids',
  'task_ids',
  'run_ids',
]);

/** 解析 JSON 时将所有 ID 字段保持为精确十进制字符串，彻底规避 64 位整数精度丢失。 */
export function parseTeamJson(source: string): unknown {
  const replacements: Array<{ start: number; end: number; text: string }> = [];
  let cursor = 0;
  const fail = () => {
    throw new SyntaxError('Team 接口响应 JSON 格式无效');
  };
  const skipSpace = () => {
    while (/[\t\n\r ]/.test(source[cursor] || '\0')) cursor++;
  };
  function readString(): string {
    const start = cursor;
    if (source[cursor++] !== '"') return fail();
    while (cursor < source.length) {
      const ch = source[cursor++];
      if (ch === '\\') {
        cursor++;
        continue;
      }
      if (ch === '"') return JSON.parse(source.slice(start, cursor)) as string;
    }
    return fail();
  }
  function walk(field = '', depth = 0): void {
    if (depth > 256) throw new SyntaxError('Team 接口响应嵌套过深');
    skipSpace();
    const ch = source[cursor];
    if (ch === '{') {
      cursor++;
      skipSpace();
      if (source[cursor] === '}') {
        cursor++;
        return;
      }
      for (;;) {
        skipSpace();
        const key = readString();
        skipSpace();
        if (source[cursor++] !== ':') fail();
        walk(key, depth + 1);
        skipSpace();
        const sep = source[cursor++];
        if (sep === '}') return;
        if (sep !== ',') fail();
      }
    }
    if (ch === '[') {
      cursor++;
      skipSpace();
      if (source[cursor] === ']') {
        cursor++;
        return;
      }
      const itemField = TEAM_ID_ARRAY_FIELDS.has(field) ? 'team_id' : '';
      for (;;) {
        walk(itemField, depth + 1);
        skipSpace();
        const sep = source[cursor++];
        if (sep === ']') return;
        if (sep !== ',') fail();
      }
    }
    if (ch === '"') {
      readString();
      return;
    }
    for (const literal of ['true', 'false', 'null']) {
      if (source.startsWith(literal, cursor)) {
        cursor += literal.length;
        return;
      }
    }
    const match = source.slice(cursor).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);
    if (!match) return fail();
    const token = match[0];
    const start = cursor;
    cursor += token.length;
    if (TEAM_ID_FIELDS.has(field) && /^[1-9]\d*$/.test(token)) {
      replacements.push({ start, end: cursor, text: JSON.stringify(token) });
    }
  }
  walk();
  skipSpace();
  if (cursor !== source.length) fail();
  let output = '';
  let offset = 0;
  for (const item of replacements) {
    output += source.slice(offset, item.start) + item.text;
    offset = item.end;
  }
  return JSON.parse(output + source.slice(offset));
}
