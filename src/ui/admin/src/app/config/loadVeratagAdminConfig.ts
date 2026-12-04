export type VeratagAdminPage = 'general' | 'disclosures' | 'synchronization' | 'settings'
export type VeratagAdminConfig = Readonly<{
  currentPage: VeratagAdminPage
  cmsDisplayName: string
  kindWord: string
  restApiBaseUrl: string
  authHeaderName: string
  authToken: string
  assetBaseUrl: string
  userLanguage: string
  channelDashboardUrl: string
  currentUserDisplayName: string
  settingsPageUrl: string
  iconsBaseUrl: string
  statusIcons: Readonly<{ success: string; failure: string }>
  formIcons: Readonly<{ selectChevron: string; server: string; userRound: string }>
  wordmarkUrl: string
}>

declare global {
  interface Window {
    veratagAdminConfig?: unknown
  }
}
export class HostBootstrapError extends Error {}
function record(value: unknown, path: string): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value))
    throw new HostBootstrapError(`Invalid ${path}`)
  return Object.fromEntries(Object.entries(value))
}
function string(value: unknown, path: string, empty = false): string {
  if (typeof value !== 'string' || (!empty && !value.trim()))
    throw new HostBootstrapError(`Invalid ${path}`)
  return value
}
export function loadVeratagAdminConfig(): VeratagAdminConfig {
  const value = record(window.veratagAdminConfig, 'host configuration')
  const currentPage = value.currentPage
  if (
    currentPage !== 'general' &&
    currentPage !== 'disclosures' &&
    currentPage !== 'synchronization' &&
    currentPage !== 'settings'
  )
    throw new HostBootstrapError('Invalid currentPage')
  const status = record(value.statusIcons, 'statusIcons')
  const form = record(value.formIcons, 'formIcons')
  const restApiBaseUrl = string(value.restApiBaseUrl, 'restApiBaseUrl')
  if (!restApiBaseUrl.endsWith('/')) throw new HostBootstrapError('Invalid restApiBaseUrl')
  return {
    currentPage,
    restApiBaseUrl,
    cmsDisplayName: string(value.cmsDisplayName, 'cmsDisplayName'),
    kindWord: string(value.kindWord, 'kindWord'),
    authHeaderName: string(value.authHeaderName, 'authHeaderName'),
    authToken: string(value.authToken, 'authToken'),
    assetBaseUrl: string(value.assetBaseUrl, 'assetBaseUrl'),
    userLanguage: string(value.userLanguage, 'userLanguage'),
    channelDashboardUrl: string(value.channelDashboardUrl, 'channelDashboardUrl', true),
    currentUserDisplayName: string(value.currentUserDisplayName, 'currentUserDisplayName'),
    settingsPageUrl: string(value.settingsPageUrl, 'settingsPageUrl'),
    iconsBaseUrl: string(value.iconsBaseUrl, 'iconsBaseUrl'),
    statusIcons: {
      success: string(status.success, 'statusIcons.success'),
      failure: string(status.failure, 'statusIcons.failure'),
    },
    formIcons: {
      selectChevron: string(form.selectChevron, 'formIcons.selectChevron'),
      server: string(form.server, 'formIcons.server'),
      userRound: string(form.userRound, 'formIcons.userRound'),
    },
    wordmarkUrl: string(value.wordmarkUrl, 'wordmarkUrl'),
  }
}
