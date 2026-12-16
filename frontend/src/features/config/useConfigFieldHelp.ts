import { computed } from 'vue';
import type { ConfigField as Field } from './contracts';

interface HelpSegment {
  leading: string;
  key: string;
  val: string;
  raw: string;
  sep: string;
}

export function useConfigFieldHelp(props: { field: Field }) {
  /** 将分号分隔的 key=value 说明拆为内联结构化标签，保持总文本逐字符不变。 */
  const structuredHelp = computed<HelpSegment[] | null>(() => {
    const text = props.field.help;
    if (!text || !/[;；]/.test(text) || !/[A-Za-z0-9_]+=/.test(text)) return null;
    const tokens = text.split(/([;；])/);
    const segments: HelpSegment[] = [];
    let kvCount = 0;
    for (let i = 0; i < tokens.length; i += 2) {
      const seg = tokens[i] ?? '';
      const sep = tokens[i + 1] ?? '';
      const match = seg.match(/^(\s*)([A-Za-z0-9_.-]+)=([\s\S]*)$/);
      if (match) {
        kvCount++;
        segments.push({
          leading: match[1] ?? '',
          key: match[2] ?? '',
          val: match[3] ?? '',
          raw: '',
          sep,
        });
      } else if (seg || sep) {
        segments.push({ leading: '', key: '', val: '', raw: seg, sep });
      }
    }
    return kvCount >= 2 ? segments : null;
  });

  const HELP_PREVIEW_LIMIT = 40;
  const CRITICAL_HELP_LIMIT = 72;
  const CRITICAL_HELP_MARKERS = ['重启', '默认关闭', '默认开启', '高风险', '不可', '必须', '仅保存', '留空'];

  /** 所有字段只展示短说明；含关键警告的字段放宽到 72 字，不再提供“详情”展开。 */
  const fullHelp = computed(() => (props.field.help || '').trim());
  const helpLimit = computed(() =>
    CRITICAL_HELP_MARKERS.some((marker) => fullHelp.value.includes(marker))
      ? CRITICAL_HELP_LIMIT
      : HELP_PREVIEW_LIMIT,
  );
  const shortHelp = computed(() => {
    const text = fullHelp.value;
    const limit = helpLimit.value;
    if (text.length <= limit) return text;
    const window = text.slice(0, limit);
    const punct = Math.max(...['。', '；', '，', '、'].map((mark) => window.lastIndexOf(mark)));
    const end = punct >= Math.min(18, Math.floor(limit / 2)) ? punct + 1 : limit;
    const preview = text.slice(0, end).replace(/[，、；：\s]+$/, '');
    return `${preview}${preview.length < text.length ? '…' : ''}`;
  });
  const structuredSummary = computed(() => {
    const segments = structuredHelp.value;
    if (!segments) return '';
    if (segments.some((segment) => !segment.key && segment.raw.trim())) return shortHelp.value;
    const keys = segments.map((segment) => segment.key).filter(Boolean);
    const booleanOnly =
      keys.length >= 2 && keys.every((key) => ['true', 'false'].includes(key.toLowerCase()));
    return keys.length >= 2 && !booleanOnly ? keys.join(' / ') : shortHelp.value;
  });
  const showStructuredFull = computed(
    () => !!structuredHelp.value && fullHelp.value.length <= helpLimit.value,
  );
  const compactHelp = computed(() => (structuredHelp.value ? structuredSummary.value : shortHelp.value));

  return { structuredHelp, showStructuredFull, compactHelp };
}
