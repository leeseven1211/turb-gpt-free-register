import { computed, nextTick, reactive, ref } from 'vue';
import type { ConfigDraftOwner } from './contracts';
import {
  destination,
  domainsFor,
  fieldDestination,
  findDestination,
  menus,
  menuStorageKey,
  orderedMenus,
  searchText,
  settingGroups,
  subsectionsFor,
  visibleFields,
  type Destination,
} from './navigation';

export function useConfigNavigation(props: { owner: ConfigDraftOwner }) {
  const query = ref('');

  const current = reactive<Destination>({ menu: '', domain: '', section: '' });

  const root = ref<HTMLElement>();

  const rememberedDomains: Record<string, string> = {};

  const rememberedSections: Record<string, string> = {};

  const isSearching = computed(() => Boolean(query.value.trim()));

  const domainNames = computed(() => domainsFor(current.menu, props.owner.fields.value));

  const sections = computed(() => subsectionsFor(current.domain, props.owner.fields.value));

  const fields = computed(() => visibleFields(props.owner, current, isSearching.value));

  const groups = computed(() => settingGroups(current.domain, fields.value));

  function remember() {
    try {
      localStorage.setItem(menuStorageKey, current.domain || current.menu);
    } catch {
      /* 本地仅记忆导航分组，不持久化任何配置值。 */
    }
  }

  function resetViewport() {
    void nextTick(() => {
      const content = root.value?.querySelector<HTMLElement>('.config-vue-content');
      const scrolled = !!(
        content?.scrollTop ||
        content?.scrollLeft ||
        window.scrollY ||
        window.scrollX ||
        document.documentElement.scrollTop
      );
      if (content) {
        content.scrollTop = 0;
        content.scrollLeft = 0;
      }
      if (scrolled) window.scrollTo({ top: 0, left: 0, behavior: 'auto' });
    });
  }

  function selectMenu(name: string) {
    const next = destination(name, props.owner.fields.value);
    if (menus[name] && rememberedDomains[next.menu]) next.domain = rememberedDomains[next.menu]!;
    next.section =
      rememberedSections[next.domain] || subsectionsFor(next.domain, props.owner.fields.value)[0] || '';
    Object.assign(current, next);
    remember();
    resetViewport();
  }

  function selectDomain(name: string) {
    current.domain = name;
    rememberedDomains[current.menu] = name;
    current.section = rememberedSections[name] || subsectionsFor(name, props.owner.fields.value)[0] || '';
    remember();
    resetViewport();
  }

  function selectSection(name: string) {
    current.section = name;
    rememberedSections[current.domain] = name;
    resetViewport();
  }

  function search(value: string) {
    query.value = value;
    const found = findDestination(value, props.owner.fields.value, current.menu);
    if (
      !found ||
      (current.menu === found.menu && current.domain === found.domain && current.section === found.section)
    ) {
      return;
    }
    Object.assign(current, found);
    resetViewport();
  }

  async function focusField(key: string) {
    const field = props.owner.field(key);
    if (!field) return;
    if (
      query.value.trim() &&
      !searchText(field, props.owner.fields.value).includes(query.value.trim().toLowerCase())
    ) {
      query.value = '';
    }
    Object.assign(current, fieldDestination(field, props.owner.fields.value));
    remember();
    await nextTick();
    const wrapper = Array.from(root.value?.querySelectorAll<HTMLElement>('[data-config-setting]') || []).find(
      (element) => element.dataset.configSetting === key,
    );
    wrapper?.querySelectorAll<HTMLDetailsElement>('details').forEach((element) => {
      element.open = true;
    });
    const details = wrapper?.closest('details');
    if (details) details.open = true;
    const element = wrapper?.querySelector<HTMLElement>(
      'input:not([type=hidden]),select,textarea,summary,button',
    );
    element?.focus();
    element?.scrollIntoView?.({ block: 'nearest' });
  }

  function syncFields() {
    const menuList = orderedMenus(props.owner.fields.value);
    if (!menuList.length) return;
    if (!current.menu) {
      let saved = '';
      try {
        saved = localStorage.getItem(menuStorageKey) || '';
      } catch {
        /* 忽略本地存储读取异常 */
      }
      Object.assign(current, destination(saved || menuList[0]!, props.owner.fields.value));
    }
    if (!menuList.includes(current.menu))
      Object.assign(current, destination(menuList[0]!, props.owner.fields.value));
    if (!domainNames.value.includes(current.domain)) current.domain = domainNames.value[0] || current.menu;
    if (!sections.value.includes(current.section)) current.section = sections.value[0] || '';
  }

  return {
    query,
    current,
    root,
    isSearching,
    domainNames,
    sections,
    fields,
    groups,
    selectMenu,
    selectDomain,
    selectSection,
    search,
    focusField,
    syncFields,
  };
}
