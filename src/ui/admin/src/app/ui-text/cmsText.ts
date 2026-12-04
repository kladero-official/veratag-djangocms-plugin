import type { CmsUiText } from './CmsUiText'

export const cmsText = {
  welcomeIntro:
    'Welcome aboard! The vera[tag] {{cms}} {{kind}} connects your {{site}} to the vera[tag] platform.',
  welcomeHowTitle: 'How the vera[tag] {{cms}} {{kind}} works',
  welcomeConnect:
    'Once you connect the vera[tag] {{cms}} {{kind}} to the corresponding channel in the vera[tag] platform, it can receive disclosure data.',
  welcomePullPush:
    'The vera[tag] {{cms}} {{kind}} periodically pulls disclosure data or receives authenticated changes as they happen.',
  welcomeVisitor:
    'When a visitor requests a page on your {{site}}, the vera[tag] {{kind}} provides the relevant disclosure data and renderer.',
  channelOverviewIntro:
    'These are the channel details registered on the vera[tag] platform for this {{site}}.',
  setupRequiredIntro:
    'The vera[tag] {{cms}} {{kind}} is not fully configured because a pull API key is missing.',
  setupRequiredHelp:
    'Connect this {{site}} using the setup instructions in the vera[tag] platform.',
  contentOverviewStoredIntro:
    'These items are stored in the local vera[tag] database for this {{site}}.',
  contentOverviewStoredCount:
    'The local vera[tag] database currently contains the following items.',
  rendererExplanation: 'The vera[tag] {{cms}} {{kind}} also stores the vera[tag] renderer locally.',
  rendererLocalExplanation:
    'The required renderer scripts are cached and served by this {{cms}} {{kind}}.',
  latestPullExplanation:
    'The vera[tag] {{cms}} {{kind}} regularly retrieves disclosure data from the vera[tag] platform.',
  latestPullRequiresConnection:
    'Connect the vera[tag] {{cms}} {{kind}} with the platform by configuring a pull API key.',
  latestPullNextRun:
    'The vera[tag] {{cms}} {{kind}} will perform the next pull synchronization at {{nextRun}}.',
  latestPushExplanation:
    'The vera[tag] platform can push updates to the vera[tag] {{cms}} {{kind}}, which updates its local database.',
  mockEndpointExplanation:
    'In development mode, a local simulated push request uses the public bearer-authenticated endpoint.',
  verificationIntro: 'vera[tag] must verify administrative access to this {{site}}.',
  verificationSiteAccess:
    'You must retain administrative access to this {{site}} to maintain verification.',
  verificationCreateInstruction:
    'Allow the vera[tag] {{cms}} {{kind}} to serve the required verification token at the well-known URL.',
  verificationRetainAccess:
    'Keep administrative access to this {{site}} while the channel remains connected.',
  languageSitePreferred:
    'Site-preferred: Serve disclosures in the active language of your {{site}}.',
  languageFallback:
    "Use the configured fallback when disclosure text is unavailable in the {{site}}'s language.",
  removalConfirm:
    'This permanently deletes local vera[tag] disclosures, connection credentials and settings on this {{site}}, and removes the remote push configuration where possible. This cannot be undone.',
  removalSuccess:
    'The vera[tag] {{cms}} {{kind}} is disconnected, and the remote push configuration was removed.',
  removalRemoteWarning:
    'The local connection was removed, but the vera[tag] platform did not confirm removal of the remote push configuration.',
  removalFailure: 'Unable to remove this vera[tag] {{cms}} {{kind}} connection.',
  removalIntro: 'Disconnect this vera[tag] {{cms}} {{kind}} from the vera[tag] platform.',
  removalLocalData:
    'All locally stored disclosures, API credentials and related synchronization data on this {{site}} will be deleted.',
  removalFreshInstall: 'The vera[tag] {{cms}} {{kind}} then returns to its fresh-install state.',
  removalPlatformScope:
    "The platform's disclosure data is not deleted; only this {{site}}'s connection and remote push configuration are affected.",
  removalReconnect: 'To reconnect the vera[tag] {{cms}} {{kind}}, configure a new pull API key.',
  pullKeyPurpose:
    'The pull API key lets the vera[tag] {{cms}} {{kind}} securely fetch channel disclosures.',
  pullKeyExplanation:
    'The vera[tag] {{cms}} {{kind}} uses this credential for authenticated HTTPS requests.',
  pullPeriodicExplanation:
    'The vera[tag] {{cms}} {{kind}} automatically synchronizes at regular 45-minute intervals after connection.',
  pushSecretPurpose:
    'A push synchronization secret is unique to this vera[tag] {{cms}} {{kind}} installation.',
  pushEndpointExplanation:
    'The vera[tag] platform delivers updates to this {{site}} through the bearer-authenticated URL below.',
  debugCurrentHostTime: 'Current django CMS server time',
  debugSchedulerDisabled: 'Recurring command registration disabled',
  adminDocumentTitle: 'vera[tag] django CMS | Kladero',
  adminKindLabel: 'django CMS extension',
} satisfies CmsUiText
