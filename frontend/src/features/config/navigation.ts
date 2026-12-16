/** 配置导航兼容入口，保留原公开名称，定义与投影分别维护。 */
export { menus, aliases, plans, actions, menuStorageKey, proxyPrefixes } from './navigationDefinitions';
export { overrides } from './navigationAssignments';
export {
  emailConfigSectionForKey,
  proxyConfigSectionForKey,
  smsConfigSectionForKey,
  cpaConfigSectionForKey,
  sub2apiConfigSectionForKey,
} from './navigationSections';
export {
  fieldDomain,
  menuFor,
  projectedFields,
  orderedMenus,
  domainsFor,
  schemaOptions,
  registrationDriverValue,
  subsectionFor,
  subsectionsFor,
  destination,
  fieldDestination,
  searchText,
  findDestination,
  visibleFields,
  settingGroups,
  navigationCategory,
} from './navigationProjection';
export type { Destination } from './navigationDefinitions';
