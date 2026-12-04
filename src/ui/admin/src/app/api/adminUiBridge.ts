import { loadVeratagAdminConfig } from '../config/loadVeratagAdminConfig'

/** Mirrors the backend's ChannelVisitorDisclosureLanguageModeKey unique_name values exactly. */
export type ChannelVisitorDisclosureLanguageMode = 'visitor_preferred' | 'server_preferred'

/** Mirrors the backend's LanguageKey enum's bcp47 values exactly. */
export type SupportedDisclosureLanguage =
  | 'bg'
  | 'hr'
  | 'cs'
  | 'da'
  | 'nl'
  | 'en'
  | 'et'
  | 'fi'
  | 'fr'
  | 'de'
  | 'el'
  | 'hu'
  | 'ga'
  | 'it'
  | 'lv'
  | 'lt'
  | 'mt'
  | 'pl'
  | 'pt'
  | 'ro'
  | 'sk'
  | 'sl'
  | 'es'
  | 'sv'

export const SUPPORTED_DISCLOSURE_LANGUAGES: readonly SupportedDisclosureLanguage[] = [
  'bg',
  'hr',
  'cs',
  'da',
  'nl',
  'en',
  'et',
  'fi',
  'fr',
  'de',
  'el',
  'hu',
  'ga',
  'it',
  'lv',
  'lt',
  'mt',
  'pl',
  'pt',
  'ro',
  'sk',
  'sl',
  'es',
  'sv',
]

/**
 * The backend-ground-truth visitor disclosure language settings for this
 * channel, synced via /pull-synchronization. `hasBeenSynced` is false only before
 * the very first successful sync has ever populated these — the admin UI
 * must not show the editable section until this is true, since there is no
 * meaningful local default to show or edit before then.
 */
export type ChannelVisitorDisclosureLanguageSettings = {
  preferredMode: ChannelVisitorDisclosureLanguageMode | ''
  fallbackLanguageBcp47: SupportedDisclosureLanguage | ''
  hasBeenSynced: boolean
}

type SettingsResponse = {
  apiKey: string
  channelDashboardUrl: string
  channelDisplayName: string
  channelVisitorDisclosureLanguageSettings: ChannelVisitorDisclosureLanguageSettings
  compatibility: CompatibilityStatus
  hasConnectedSuccessfullyAtLeastOnce: boolean
  /** Setup checklist from hosts that need one-time setup; absent on hosts that do not. */
  hostSetup?: HostSetupStatus
  lastPullSynchronizationStatus: PullSynchronizationAttemptStatus
  veratagDashboardBaseUrl: string
}

/** Whether this plugin's own release is still accepted by the backend — see CompatibilityCheckApiService. */
export type CompatibilityStatus = {
  status: 'ok' | 'update_required' | 'disabled'
  message: string | null
}


type VerificationFileState = { exists: boolean; token: string; url: string }

export type HostSetupCheck = {
  id: string
  label: string
  state: 'ok' | 'warning' | 'action_required'
  detail: string
}

/** Host-provided setup checklist. The host words every string; the UI only renders them. */
export type HostSetupStatus = {
  title: string
  checks: HostSetupCheck[]
  actionLabel: string
  actionRequired: boolean
}

type PullSynchronizationAttemptStatus = {
  httpResponseCode: number
  httpStatusText: string
  message: string
  ok: boolean
  receivedDisclosureEntryCount: number | null
  statusSource: 'local-plugin' | 'remote-backend-response' | 'remote-http-protocol'
  updated_at: string
}

const EMPTY_PULL_SYNCHRONIZATION_STATUS: PullSynchronizationAttemptStatus = {
  httpResponseCode: 0,
  httpStatusText: '',
  message: '',
  ok: false,
  receivedDisclosureEntryCount: null,
  statusSource: 'local-plugin',
  updated_at: '',
}

type PullSynchronizationStatusResponse = {
  entryCount: number | null
  lastPullSynchronizationStatus: PullSynchronizationAttemptStatus
  nextPullSynchronizationAt: string | null
  storedContentCount: number
  storedContentSynchronizedAt: string | null
}

type PullSynchronizationRunResponse = PullSynchronizationStatusResponse & {
  batchId: number | null
  message: string
  ok: boolean
}

type SettingsUpdatePayload = {
  apiKey?: string
}

type RawRenderScriptStatus = {
  fileName: string
  requiredVersion: string
  cachedVersion: string | null
  lastFetchOk: boolean
  lastFetchErrorMessage: string | null
  lastFetchAt: string | null
}

type RenderScriptSyncStatusResponse = {
  ok: boolean
  message: string
  statuses: RawRenderScriptStatus[]
}

type RawIssue = {
  id: number | null
  reason: string
  impact: string
  message: string
  detectedAt: string | null
}

type RawEmbeddedPushApiStatus = {
  configured: boolean
  enabled: boolean
  hasSecret: boolean
  secretStub: string | null
  lastPushAttemptAt: string | null
  lastPushAttemptStatus: string | null
  lastPushAttemptStatusMessage: string | null
  lastSuccessfulPushAt: string | null
  lastSuccessfulPushMessage: string | null
}

type RawConfigurationEntry = {
  name: string
  issues: RawIssue[]
  placementRefs: string[]
  slots: Record<string, Record<string, { templateRef: string } | { custom: string }>>
}

type RawPlacementEntry = {
  name: string
  issues: RawIssue[]
  schema: { schemaName: string; schemaVersion: string }
  renderScript: { fileName: string; scriptReleaseVersion: string }
  rawParams: unknown
  slotBindings: Record<string, string>
}

type RawTextTemplateEntry = {
  name: string
  issues: RawIssue[]
  texts: Record<string, string>
}

type RawContentItem = {
  contentId: string
  contentType: string
  contentHtmlTag: string
  contentDisplay: unknown
  disclosureType: string | null
  configurationRef: string | null
  shouldBeDisclosed: boolean | null
  issues: RawIssue[]
}

type RawPage = { pageUrl: string; content: RawContentItem[] }

export type ContentOverviewIssue = RawIssue

export type ContentOverviewItem = {
  id: string
  pageUrl: string
  contentType: string
  contentHtmlTag: string
  contentDisplay: unknown
  disclosureType: string | null
  configurationRef: string | null
  configurationName: string | null
  isDisclosed: boolean | null
  issues: ContentOverviewIssue[]
}

export type ContentOverviewPage = {
  content: ContentOverviewItem[]
  totalPages: number
  totalElements: number
  pageNumber: number
  pageSize: number
  first: boolean
  last: boolean
  numberOfElements: number
  empty: boolean
}

export type ContentOverviewPageUrlOption = { pageUrl: string; contentCount: number }

export type ContentOverviewSortField =
  | 'ADDED_ORDER'
  | 'CONTENT_TYPE'
  | 'DISCLOSURE_TYPE'
  | 'PAGE_URL'
export type ContentOverviewSortDirection = 'asc' | 'desc'

export type ContentOverviewQuery = {
  searchText: string
  contentTypes: readonly string[]
  disclosureTypes: readonly string[]
  pageUrls: readonly string[]
  isDisclosed: boolean | null
  issueImpacts: readonly string[]
  sortBy: ContentOverviewSortField | null
  sortDir: ContentOverviewSortDirection
  pageNumber: number
  pageSize: number
}

/** Mirrors the backend's CmsPluginChannelPathsDto — every value is a path relative to veratagDashboardBaseUrl. */
type RawChannelPaths = {
  channelDashboardPath: string
  channelDisclosureConfigurationsPath: string
  channelDisclosureTextTemplatesPath: string
  channelDisclosurePlacementsPath: string
  channelContentManagementPath: string
  channelSettingsPath: string
}

type RawDisclosuresResponse = {
  channelDetails: {
    displayName: string | null
    paths: RawChannelPaths
    pushApiStatus: RawEmbeddedPushApiStatus | null
  }
  configurations: Record<string, RawConfigurationEntry>
  placements: Record<string, RawPlacementEntry>
  textTemplates: Record<string, RawTextTemplateEntry>
  pages: RawPage[]
}

type PushApiStatus = {
  configured: boolean
  enabled: boolean
  endpointUrl: string | null
  hasCredential: boolean
  secretStub: string | null
  lastPushAttemptAt: string | null
  lastPushAttemptStatus: 'SUCCESS' | 'FAILURE' | null
  lastPushAttemptStatusMessage: string | null
  lastSuccessfulPushAt: string | null
  lastSuccessfulPushMessage: string | null
  /** The public push route is independent of configured connection state and callback display URL. */
  receivingUrl: string
}

type PushReceivedLogEntry = {
  id: number
  receivedAt: string
  instruction: string
  ref: string | null
  appliedSuccessfully: boolean
  errorMessage: string | null
}

export type PushReceivedLogPage = {
  content: PushReceivedLogEntry[]
  totalPages: number
  totalElements: number
  pageNumber: number
  pageSize: number
  first: boolean
  last: boolean
  numberOfElements: number
  empty: boolean
}

const EMPTY_PUSH_API_STATUS: PushApiStatus = {
  configured: false,
  enabled: false,
  endpointUrl: null,
  hasCredential: false,
  secretStub: null,
  lastPushAttemptAt: null,
  lastPushAttemptStatus: null,
  lastPushAttemptStatusMessage: null,
  lastSuccessfulPushAt: null,
  lastSuccessfulPushMessage: null,
  receivingUrl: '',
}

function dispatchSettingsUpdatedEvent(settings: SettingsResponse): void {
  window.dispatchEvent(
    new CustomEvent<SettingsResponse>('veratag:settings-updated', { detail: settings }),
  )
}

class BridgeDecodeError extends Error {}
type Decoder<T> = (value: unknown) => T
function obj(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== 'object' || Array.isArray(value))
    throw new BridgeDecodeError('Expected a response object')
  return Object.fromEntries(Object.entries(value))
}
function str(value: unknown): string {
  if (typeof value !== 'string') throw new BridgeDecodeError('Expected a response string')
  return value
}
function num(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value))
    throw new BridgeDecodeError('Expected a finite response number')
  return value
}
function bool(value: unknown): boolean {
  if (typeof value !== 'boolean') throw new BridgeDecodeError('Expected a response boolean')
  return value
}
function nullable<T>(value: unknown, decode: Decoder<T>): T | null {
  return value === null ? null : decode(value)
}
function list<T>(value: unknown, decode: Decoder<T>): T[] {
  if (!Array.isArray(value)) throw new BridgeDecodeError('Expected a response array')
  return value.map((item: unknown) => decode(item))
}
function map<T>(value: unknown, decode: Decoder<T>): Record<string, T> {
  return Object.fromEntries(Object.entries(obj(value)).map(([key, item]) => [key, decode(item)]))
}
function literal<T extends string>(value: unknown, choices: readonly T[]): T {
  for (const choice of choices) if (choice === value) return choice
  throw new BridgeDecodeError('Unexpected response enum')
}
function jsonTree(value: unknown): unknown {
  if (value === null || typeof value === 'string' || typeof value === 'boolean') return value
  if (typeof value === 'number') return num(value)
  if (Array.isArray(value)) return list(value, jsonTree)
  return map(value, jsonTree)
}
function language(value: unknown): ChannelVisitorDisclosureLanguageSettings {
  const x = obj(value)
  return {
    preferredMode: literal(x.preferredMode, ['visitor_preferred', 'server_preferred', '']),
    fallbackLanguageBcp47: literal(x.fallbackLanguageBcp47, [
      ...SUPPORTED_DISCLOSURE_LANGUAGES,
      '',
    ]),
    hasBeenSynced: bool(x.hasBeenSynced),
  }
}
function compatibility(value: unknown): CompatibilityStatus {
  const x = obj(value)
  return {
    status: literal(x.status, ['ok', 'disabled', 'update_required']),
    message: nullable(x.message, str),
  }
}
function hostSetup(value: unknown): HostSetupStatus {
  const x = obj(value)
  return {
    title: str(x.title),
    actionLabel: str(x.actionLabel),
    actionRequired: bool(x.actionRequired),
    checks: list(x.checks, (value): HostSetupCheck => {
      const y = obj(value)
      return {
        id: str(y.id),
        label: str(y.label),
        state: literal(y.state, ['ok', 'warning', 'action_required']),
        detail: str(y.detail),
      }
    }),
  }
}
function attempt(value: unknown): PullSynchronizationAttemptStatus {
  const x = obj(value)
  return {
    httpResponseCode: num(x.httpResponseCode),
    httpStatusText: str(x.httpStatusText),
    message: str(x.message),
    ok: bool(x.ok),
    receivedDisclosureEntryCount: nullable(x.receivedDisclosureEntryCount, num),
    statusSource: literal(x.statusSource, [
      'local-plugin',
      'remote-backend-response',
      'remote-http-protocol',
    ]),
    updated_at: str(x.updated_at),
  }
}
function settingsDecoder(value: unknown): SettingsResponse {
  const x = obj(value)
  return {
    apiKey: str(x.apiKey),
    channelDashboardUrl: str(x.channelDashboardUrl),
    channelDisplayName: str(x.channelDisplayName),
    channelVisitorDisclosureLanguageSettings: language(x.channelVisitorDisclosureLanguageSettings),
    compatibility: compatibility(x.compatibility),
    hasConnectedSuccessfullyAtLeastOnce: bool(x.hasConnectedSuccessfullyAtLeastOnce),
    lastPullSynchronizationStatus: attempt(x.lastPullSynchronizationStatus),
    veratagDashboardBaseUrl: str(x.veratagDashboardBaseUrl),
    ...(x.hostSetup === undefined ? {} : { hostSetup: hostSetup(x.hostSetup) }),
  }
}
function verification(value: unknown): { verificationFile: VerificationFileState } {
  const x = obj(obj(value).verificationFile)
  return { verificationFile: { exists: bool(x.exists), token: str(x.token), url: str(x.url) } }
}
function pullStatus(value: unknown): PullSynchronizationStatusResponse {
  const x = obj(value)
  return {
    entryCount: nullable(x.entryCount, num),
    lastPullSynchronizationStatus: attempt(x.lastPullSynchronizationStatus),
    nextPullSynchronizationAt: nullable(x.nextPullSynchronizationAt, str),
    storedContentCount: num(x.storedContentCount),
    storedContentSynchronizedAt: nullable(x.storedContentSynchronizedAt, str),
  }
}
function pullRun(value: unknown): PullSynchronizationRunResponse {
  const x = obj(value)
  return {
    ...pullStatus(value),
    batchId: nullable(x.batchId, num),
    message: str(x.message),
    ok: bool(x.ok),
  }
}
function renderer(value: unknown): RenderScriptSyncStatusResponse {
  const x = obj(value)
  return {
    ok: bool(x.ok),
    message: str(x.message),
    statuses: list(x.statuses, (item): RawRenderScriptStatus => {
      const y = obj(item)
      return {
        fileName: str(y.fileName),
        requiredVersion: str(y.requiredVersion),
        cachedVersion: nullable(y.cachedVersion, str),
        lastFetchOk: bool(y.lastFetchOk),
        lastFetchErrorMessage: nullable(y.lastFetchErrorMessage, str),
        lastFetchAt: nullable(y.lastFetchAt, str),
      }
    }),
  }
}
function issue(value: unknown): RawIssue {
  const x = obj(value)
  return {
    id: nullable(x.id, num),
    reason: str(x.reason),
    impact: str(x.impact),
    message: str(x.message),
    detectedAt: nullable(x.detectedAt, str),
  }
}
function configuration(value: unknown): RawConfigurationEntry {
  const x = obj(value)
  return {
    name: str(x.name),
    issues: list(x.issues, issue),
    placementRefs: list(x.placementRefs, str),
    slots: map(x.slots, (v) =>
      map(v, (item) => {
        const y = obj(item)
        if (Object.keys(y).length !== 1) throw new BridgeDecodeError('Invalid slot value')
        if ('custom' in y) return { custom: str(y.custom) }
        return { templateRef: str(y.templateRef) }
      }),
    ),
  }
}
function placement(value: unknown): RawPlacementEntry {
  const x = obj(value),
    schema = obj(x.schema),
    script = obj(x.renderScript)
  return {
    name: str(x.name),
    issues: list(x.issues, issue),
    schema: { schemaName: str(schema.schemaName), schemaVersion: str(schema.schemaVersion) },
    renderScript: {
      fileName: str(script.fileName),
      scriptReleaseVersion: str(script.scriptReleaseVersion),
    },
    rawParams: jsonTree(x.rawParams),
    slotBindings: map(x.slotBindings, str),
  }
}
function template(value: unknown): RawTextTemplateEntry {
  const x = obj(value)
  return { name: str(x.name), issues: list(x.issues, issue), texts: map(x.texts, str) }
}
function content(value: unknown): RawContentItem {
  const x = obj(value)
  return {
    contentId: str(x.contentId),
    contentType: str(x.contentType),
    contentHtmlTag: str(x.contentHtmlTag),
    contentDisplay: jsonTree(x.contentDisplay),
    disclosureType: nullable(x.disclosureType, str),
    configurationRef: nullable(x.configurationRef, str),
    shouldBeDisclosed: nullable(x.shouldBeDisclosed, bool),
    issues: list(x.issues, issue),
  }
}
function embedded(value: unknown): RawEmbeddedPushApiStatus {
  const x = obj(value)
  return {
    configured: bool(x.configured),
    enabled: bool(x.enabled),
    hasSecret: bool(x.hasSecret),
    secretStub: nullable(x.secretStub, str),
    lastPushAttemptAt: nullable(x.lastPushAttemptAt, str),
    lastPushAttemptStatus: nullable(x.lastPushAttemptStatus, str),
    lastPushAttemptStatusMessage: nullable(x.lastPushAttemptStatusMessage, str),
    lastSuccessfulPushAt: nullable(x.lastSuccessfulPushAt, str),
    lastSuccessfulPushMessage: nullable(x.lastSuccessfulPushMessage, str),
  }
}
function rawDisclosures(value: unknown): RawDisclosuresResponse {
  const x = obj(value),
    channel = obj(x.channelDetails),
    paths = obj(channel.paths)
  return {
    channelDetails: {
      displayName: nullable(channel.displayName, str),
      paths: {
        channelDashboardPath: str(paths.channelDashboardPath),
        channelDisclosureConfigurationsPath: str(paths.channelDisclosureConfigurationsPath),
        channelDisclosureTextTemplatesPath: str(paths.channelDisclosureTextTemplatesPath),
        channelDisclosurePlacementsPath: str(paths.channelDisclosurePlacementsPath),
        channelContentManagementPath: str(paths.channelContentManagementPath),
        channelSettingsPath: str(paths.channelSettingsPath),
      },
      pushApiStatus: nullable(channel.pushApiStatus, embedded),
    },
    configurations: map(x.configurations, configuration),
    placements: map(x.placements, placement),
    textTemplates: map(x.textTemplates, template),
    pages: list(x.pages, (item) => {
      const page = obj(item)
      return { pageUrl: str(page.pageUrl), content: list(page.content, content) }
    }),
  }
}
function page<T>(value: unknown, decode: Decoder<T>) {
  const x = obj(value)
  return {
    content: list(x.content, decode),
    totalPages: num(x.totalPages),
    totalElements: num(x.totalElements),
    pageNumber: num(x.pageNumber),
    pageSize: num(x.pageSize),
    first: bool(x.first),
    last: bool(x.last),
    numberOfElements: num(x.numberOfElements),
    empty: bool(x.empty),
  }
}
function overview(value: unknown): ContentOverviewPage {
  return page(value, (item): ContentOverviewItem => {
    const x = obj(item)
    return {
      id: str(x.id),
      pageUrl: str(x.pageUrl),
      contentType: str(x.contentType),
      contentHtmlTag: str(x.contentHtmlTag),
      contentDisplay: jsonTree(x.contentDisplay),
      disclosureType: nullable(x.disclosureType, str),
      configurationRef: nullable(x.configurationRef, str),
      configurationName: nullable(x.configurationName, str),
      isDisclosed: nullable(x.isDisclosed, bool),
      issues: list(x.issues, issue),
    }
  })
}
function pageUrls(value: unknown): { pageUrls: ContentOverviewPageUrlOption[] } {
  return {
    pageUrls: list(obj(value).pageUrls, (item) => {
      const x = obj(item)
      return { pageUrl: str(x.pageUrl), contentCount: num(x.contentCount) }
    }),
  }
}
function push(value: unknown): PushApiStatus {
  const x = obj(value)
  return {
    configured: bool(x.configured),
    enabled: bool(x.enabled),
    endpointUrl: nullable(x.endpointUrl, str),
    hasCredential: bool(x.hasCredential),
    secretStub: nullable(x.secretStub, str),
    lastPushAttemptAt: nullable(x.lastPushAttemptAt, str),
    lastPushAttemptStatus: nullable(x.lastPushAttemptStatus, (item) =>
      literal(item, ['SUCCESS', 'FAILURE']),
    ),
    lastPushAttemptStatusMessage: nullable(x.lastPushAttemptStatusMessage, str),
    lastSuccessfulPushAt: nullable(x.lastSuccessfulPushAt, str),
    lastSuccessfulPushMessage: nullable(x.lastSuccessfulPushMessage, str),
    receivingUrl: str(x.receivingUrl),
  }
}
function history(value: unknown): PushReceivedLogPage {
  return page(value, (item): PushReceivedLogEntry => {
    const x = obj(item)
    return {
      id: num(x.id),
      receivedAt: str(x.receivedAt),
      instruction: str(x.instruction),
      ref: nullable(x.ref, str),
      appliedSuccessfully: bool(x.appliedSuccessfully),
      errorMessage: nullable(x.errorMessage, str),
    }
  })
}
function unregister(value: unknown): UnregisterFromChannelResult {
  const x = obj(value)
  return { ok: bool(x.ok), backendRemovalWarning: nullable(x.backendRemovalWarning, str) }
}

async function requestAdminUiBridge<TResponse>(
  path: string,
  decode: Decoder<TResponse>,
  init?: RequestInit,
): Promise<TResponse> {
  const config = loadVeratagAdminConfig()
  const response = await fetch(`${config.restApiBaseUrl}${path}`, {
    ...init,
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      [config.authHeaderName]: config.authToken,
      ...(init?.headers ?? {}),
    },
  })

  const responseData: unknown = await response.json()
  if (!response.ok) {
    const message =
      typeof responseData === 'object' &&
      responseData !== null &&
      'message' in responseData &&
      typeof responseData.message === 'string'
        ? responseData.message
        : 'Request failed.'
    throw new Error(message)
  }
  return decode(responseData)
}

export async function loadAdminSettings(): Promise<SettingsResponse> {
  const response = await requestAdminUiBridge<SettingsResponse>('settings', settingsDecoder, {
    method: 'GET',
  })
  dispatchSettingsUpdatedEvent(response)
  return response
}

export async function updateAdminSettings(
  payload: SettingsUpdatePayload,
): Promise<SettingsResponse> {
  const response = await requestAdminUiBridge<SettingsResponse>('settings', settingsDecoder, {
    body: JSON.stringify(payload),
    method: 'POST',
  })
  dispatchSettingsUpdatedEvent(response)
  return response
}

export async function updateVisitorDisclosureLanguageSettings(
  preferredMode: ChannelVisitorDisclosureLanguageMode,
  fallbackLanguageBcp47: SupportedDisclosureLanguage,
): Promise<ChannelVisitorDisclosureLanguageSettings> {
  return requestAdminUiBridge('visitor-disclosure-language-settings', language, {
    body: JSON.stringify({ preferredMode, fallbackLanguageBcp47 }),
    method: 'PUT',
  })
}

/** Runs the host's one-click setup action and returns the refreshed checklist. */
export async function runHostSetup(): Promise<HostSetupStatus> {
  return requestAdminUiBridge('host-setup', hostSetup, { body: JSON.stringify({}), method: 'POST' })
}

export async function loadVerificationFile(): Promise<{ verificationFile: VerificationFileState }> {
  return requestAdminUiBridge('verification-file', verification, { method: 'GET' })
}
export async function configureVerificationFile(
  verificationFileToken: string,
): Promise<{ verificationFile: VerificationFileState }> {
  return requestAdminUiBridge('verification-file', verification, {
    body: JSON.stringify({ verificationFileToken }),
    method: 'POST',
  })
}
export async function removeVerificationFile(): Promise<{
  verificationFile: VerificationFileState
}> {
  return requestAdminUiBridge('verification-file', verification, { method: 'DELETE' })
}

export async function runPullSynchronization(): Promise<PullSynchronizationRunResponse> {
  return requestAdminUiBridge('pull-synchronization/run', pullRun, {
    body: JSON.stringify({}),
    method: 'POST',
  })
}
export async function loadPullSynchronizationStatus(): Promise<PullSynchronizationStatusResponse> {
  return requestAdminUiBridge('pull-synchronization/status', pullStatus, { method: 'GET' })
}
export async function loadRawDisclosures(): Promise<RawDisclosuresResponse> {
  return requestAdminUiBridge('raw-disclosures', rawDisclosures, { method: 'GET' })
}

function buildContentOverviewQueryString(query: ContentOverviewQuery): string {
  const params = new URLSearchParams()
  if (query.searchText.trim() !== '') params.set('searchText', query.searchText.trim())
  for (const contentType of query.contentTypes) params.append('contentType[]', contentType)
  for (const disclosureType of query.disclosureTypes)
    params.append('disclosureType[]', disclosureType)
  for (const pageUrl of query.pageUrls) params.append('pageUrl[]', pageUrl)
  if (query.isDisclosed !== null) params.set('isDisclosed', String(query.isDisclosed))
  for (const issueImpact of query.issueImpacts) params.append('issueImpact[]', issueImpact)
  if (query.sortBy !== null) {
    params.set('sortBy', query.sortBy)
    params.set('sortDir', query.sortDir)
  }
  params.set('pageNumber', String(query.pageNumber))
  params.set('pageSize', String(query.pageSize))
  return params.toString()
}

export async function loadContentOverviewPage(
  query: ContentOverviewQuery,
): Promise<ContentOverviewPage> {
  return requestAdminUiBridge(
    `content-overview?${buildContentOverviewQueryString(query)}`,
    overview,
    {
      method: 'GET',
    },
  )
}

export async function loadContentOverviewPageUrls(): Promise<{
  pageUrls: ContentOverviewPageUrlOption[]
}> {
  return requestAdminUiBridge('content-overview/page-urls', pageUrls, { method: 'GET' })
}

export async function loadRenderScriptSyncStatus(): Promise<RenderScriptSyncStatusResponse> {
  return requestAdminUiBridge('render-script-sync/status', renderer, { method: 'GET' })
}
export async function runRenderScriptSync(): Promise<RenderScriptSyncStatusResponse> {
  return requestAdminUiBridge('render-script-sync/pull', renderer, {
    body: JSON.stringify({}),
    method: 'POST',
  })
}

export async function loadPushApiStatus(): Promise<PushApiStatus> {
  return requestAdminUiBridge('push-api', push, { method: 'GET' })
}
export async function configurePushApi(): Promise<PushApiStatus> {
  return requestAdminUiBridge('push-api', push, { body: JSON.stringify({}), method: 'PUT' })
}
export async function setPushApiEnabled(enabled: boolean): Promise<PushApiStatus> {
  return requestAdminUiBridge('push-api/enabled', push, {
    body: JSON.stringify({ enabled }),
    method: 'PATCH',
  })
}
export async function removePushApi(): Promise<PushApiStatus> {
  return requestAdminUiBridge('push-api', push, { method: 'DELETE' })
}

export type UnregisterFromChannelResult = {
  ok: boolean
  backendRemovalWarning: string | null
}

/**
 * Tells the backend to remove this channel's push API configuration, then
 * resets this plugin's own local state back to exactly how it was on a
 * fresh install — same local reset an authenticated CHANNEL_DELETE push
 * from the backend would trigger. After this resolves, every other
 * settings/status value this admin UI holds is stale and the page should
 * reload or re-fetch everything from scratch.
 */
export async function unregisterFromChannel(): Promise<UnregisterFromChannelResult> {
  return requestAdminUiBridge('unregister-from-channel', unregister, {
    body: JSON.stringify({}),
    method: 'POST',
  })
}
export async function loadPushReceivedLogPage(
  pageNumber: number,
  pageSize: number,
): Promise<PushReceivedLogPage> {
  return requestAdminUiBridge(
    `push-api/recent?pageNumber=${encodeURIComponent(String(pageNumber))}&pageSize=${encodeURIComponent(String(pageSize))}`,
    history,
    { method: 'GET' },
  )
}
export async function loadPushReceivedLog(limit = 50): Promise<PushReceivedLogEntry[]> {
  const page = await loadPushReceivedLogPage(1, limit)
  return page.content
}

export { EMPTY_PUSH_API_STATUS, EMPTY_PULL_SYNCHRONIZATION_STATUS }
export type {
  PullSynchronizationStatusResponse,
  PushApiStatus,
  PushReceivedLogEntry,
  RawChannelPaths,
  RawConfigurationEntry,
  RawContentItem,
  RawDisclosuresResponse,
  RawEmbeddedPushApiStatus,
  RawIssue,
  RawPage,
  RawPlacementEntry,
  RawRenderScriptStatus,
  RawTextTemplateEntry,
  RenderScriptSyncStatusResponse,
  SettingsResponse,
  PullSynchronizationRunResponse,
  PullSynchronizationAttemptStatus,
  VerificationFileState,
}
