<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { tasksApi, type TaskId } from '../../../api/tasks';
import { formatDateTime } from '../presentation';
import { meaningfulDetail, type TaskLog } from './model';

const props = defineProps<{
  active: boolean;
  taskId: TaskId | null;
  runId: TaskId | null;
  logs: TaskLog[];
  logsError: string;
  logsLoading: boolean;
  logsEarlier: boolean;
  logsMore: boolean;
  logsAvailable: boolean;
  logStartCursor: number | null;
  logSize: number | null;
  logUnavailableReason: string | null;
  logSearch: string;
  stepFilter: string | null;
}>();

const emit = defineEmits<{
  retry: [];
  search: [query: string];
  loadWindow: [mode: 'previous' | 'next'];
}>();

const logView = ref<'text' | 'raw'>('text');
const logSearchDraft = ref('');
// 日志筛选由服务端覆盖本 Run 全文，不能再次只按当前窗口过滤。
const filteredLogs = computed(() => props.logs);
const logDownload = (format: 'text' | 'jsonl') =>
  props.taskId && props.runId
    ? tasksApi.logDownloadUrl(props.taskId, props.runId, format, {
        stage: props.stepFilter || undefined,
        q: props.logSearch || undefined,
      })
    : '';

const logMissingText = computed(
  () =>
    ({
      not_configured: '此运行没有保存日志文件',
      file_missing: '日志文件已不存在，历史内容可能未采集或已被清理',
      path_rejected: '日志文件路径不可用',
      read_failed: '日志文件暂时无法读取',
      incomplete_last_line: '日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读',
    })[props.logUnavailableReason || ''] || '当前 Run 没有可用运行日志，可查看事件时间线',
);

const logKeys = new WeakMap<object, number>();
let logSequence = 0;
const logRows = computed(() =>
  filteredLogs.value.map((item) => {
    if (!logKeys.has(item)) logKeys.set(item, ++logSequence);
    const fields = meaningfulDetail(item.fields);
    return {
      item,
      key: logKeys.get(item),
      timestamp: item.ts ? formatDateTime(item.ts) : '时间缺失',
      detailJson: fields ? JSON.stringify(fields, null, 2) : null,
      rawJson: JSON.stringify(item, null, 2),
    };
  }),
);

watch(
  () => props.logSearch,
  (value) => {
    logSearchDraft.value = value;
  },
);
</script>
<template>
  <section
    v-show="active"
    id="tc-detail-panel-logs"
    role="tabpanel"
    aria-labelledby="tc-detail-tab-logs"
    tabindex="0"
  >
    <p v-if="logsError" class="tc-detail-error" role="alert">
      日志读取失败：{{ logsError
      }}<button type="button" :disabled="logsLoading" @click="emit('retry')">重试</button>
    </p>
    <div class="tc-log-toolbar">
      <form class="tc-log-search" role="search" @submit.prevent="emit('search', logSearchDraft)">
        <input
          v-model="logSearchDraft"
          type="search"
          aria-label="搜索本次运行完整日志"
          maxlength="1000"
          placeholder="搜索本次运行全部已保存日志"
          :disabled="!logsAvailable"
        />
        <button type="submit" :disabled="logsLoading || !logsAvailable">搜索全文</button>
        <button v-if="logSearch" type="button" :disabled="logsLoading" @click="emit('search', '')">
          清除搜索
        </button>
      </form>
      <div class="tc-log-view" role="group" aria-label="日志显示方式">
        <button type="button" :aria-pressed="logView === 'text'" @click="logView = 'text'">文本</button>
        <button
          type="button"
          aria-label="查看原始日志记录"
          :aria-pressed="logView === 'raw'"
          @click="logView = 'raw'"
        >
          原始记录
        </button>
        <a v-if="logsAvailable && runId && !logUnavailableReason" :href="logDownload('text')" download
          >下载文本</a
        >
        <a v-if="logsAvailable && runId && !logUnavailableReason" :href="logDownload('jsonl')" download
          >下载 JSONL</a
        >
        <small v-if="logsAvailable && logUnavailableReason">末条记录保存完整后可下载</small>
      </div>
    </div>
    <p v-if="logsAvailable" class="tc-detail-notice">
      已加载 {{ logs.length }} 条<template v-if="logSize != null">
        · 文件 {{ (logSize / 1024).toFixed(1) }} KB</template
      ><template v-if="logStartCursor != null"> · 起始字节 {{ logStartCursor }}</template
      >。<template v-if="logSearch || stepFilter">当前条件覆盖本次运行全部已保存日志。</template
      ><template v-else>下载可获取本次运行全部已保存内容。</template>
    </p>
    <p v-if="logsAvailable && logUnavailableReason" class="tc-detail-notice" role="status">
      {{ logMissingText }}
    </p>
    <button
      v-if="logsEarlier && logStartCursor != null"
      class="tc-load-more"
      type="button"
      :disabled="logsLoading"
      @click="emit('loadWindow', 'previous')"
    >
      加载更早日志
    </button>
    <p v-else-if="logsEarlier" class="tc-detail-notice">当前为最近记录；更早内容可从头加载。</p>
    <div v-if="!filteredLogs.length" class="tc-detail-empty" role="status">
      {{
        logsLoading
          ? '正在读取运行日志…'
          : !logsAvailable
            ? logMissingText
            : logSearch || stepFilter
              ? '本次运行全部已保存日志中没有匹配记录'
              : '此运行暂无日志'
      }}
    </div>
    <article
      v-for="row in logRows"
      :key="row.key"
      class="tc-log-line"
      :data-level="(row.item.level || 'INFO').toUpperCase()"
    >
      <div class="tc-event-meta">
        <time>{{ row.timestamp }}</time><strong
          class="tc-log-level"
          :data-level="(row.item.level || 'INFO').toUpperCase()"
          >{{ row.item.level || 'INFO' }}</strong
        ><span class="tc-log-stage">{{ row.item.stage_label || row.item.stage || '未关联步骤' }}</span
        ><small v-if="row.item.parts && row.item.parts > 1"
          >长内容 {{ row.item.part }}/{{ row.item.parts }}</small
        >
      </div>
      <pre v-if="logView === 'raw'" class="tc-log-raw">{{ row.rawJson }}</pre>
      <pre v-else class="tc-log-message">{{ row.item.message }}</pre>
      <p v-if="row.item.truncations?.length" class="tc-log-truncation">
        部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。
      </p>
      <details v-if="logView === 'text' && row.detailJson" class="tc-technical">
        <summary>技术详情</summary>
        <pre>{{ row.detailJson }}</pre>
      </details>
    </article>
    <button
      v-if="logsMore"
      class="tc-load-more"
      type="button"
      :disabled="logsLoading"
      @click="emit('loadWindow', 'next')"
    >
      {{ logsLoading ? '正在读取…' : '继续加载后续日志' }}
    </button>
  </section>
</template>
