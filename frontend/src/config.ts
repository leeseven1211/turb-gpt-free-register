import { createApp, effectScope, h, ref, watch } from 'vue';
import ConfigPage from './features/config/ConfigPage.vue';
import { createConfigApi } from './api/config';
import { createConfigDraft } from './features/config/useConfigDraft';
import { useConfigActions } from './features/config/useConfigActions';
import type { ConfigField } from './features/config/contracts';
import type { NotifyFn } from './shared/toast';

export function mountConfig(
  element: HTMLElement,
  options: {
    visible?: boolean;
    notify?: NotifyFn;
    onSaved?(): void;
    onSavedFields(fields: readonly ConfigField[]): void;
    onNavigateTasks(filters: { registration?: boolean; types?: string[] }): void;
  },
) {
  const owner = createConfigDraft({ api: createConfigApi(), notify: options.notify });
  const actionScope = effectScope();
  const actions = actionScope.run(() =>
    useConfigActions(owner, { onNavigateTasks: options.onNavigateTasks, notify: options.notify }),
  )!;
  const active = ref(options.visible !== false);
  let page: InstanceType<typeof ConfigPage> | null = null;
  const stop = watch(owner.fields, (fields) => options.onSavedFields(fields), { immediate: true });
  const stopSaved = owner.subscribeSaved(() => options.onSaved?.());
  const app = createApp({
    render: () =>
      h(ConfigPage, {
        owner,
        actions,
        active: active.value,
        notify: options.notify,
        ref: (value: unknown) => {
          page = value as InstanceType<typeof ConfigPage>;
        },
      }),
  });
  app.mount(element);
  return {
    load: () => owner.initialize(),
    refresh: () => owner.refresh({ force: true }),
    open: (name: string) => page?.open(name),
    setVisible: (visible: boolean) => {
      active.value = visible;
      actions.setPageActive(visible);
    },
    destroy: () => {
      stop();
      stopSaved();
      app.unmount();
      actionScope.stop();
      owner.dispose();
    },
  };
}
