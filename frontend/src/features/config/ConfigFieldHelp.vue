<script setup lang="ts">
import type { ConfigField as Field } from './contracts';
import { useConfigFieldHelp } from './useConfigFieldHelp';

const props = defineProps<{ field: Field; id: string }>();
const { structuredHelp, showStructuredFull, compactHelp } = useConfigFieldHelp(props);
</script>

<template>
  <p v-if="field.help" :id="`${id}-help`" class="hint" :class="{ 'is-structured-hint': showStructuredFull }">
    <template v-if="showStructuredFull">
      <span
        v-for="(part, index) in structuredHelp"
        :key="index"
        class="config-hint-segment"
        :class="{ 'is-plain': !part.key }"
      >
        <template v-if="part.key">
          <span v-if="part.leading" class="config-hint-sep">{{ part.leading }}</span>
          <span class="config-hint-key">{{ part.key }}</span>
          <span class="config-hint-eq">=</span>
          <span class="config-hint-val">{{ part.val }}</span>
        </template>
        <template v-else>{{ part.raw }}</template>
        <span v-if="part.sep" class="config-hint-sep">{{ part.sep }}</span>
      </span>
    </template>
    <template v-else>{{ compactHelp }}</template>
  </p>
</template>
