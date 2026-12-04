import { loadVeratagAdminConfig } from '../config/loadVeratagAdminConfig'
import type { CmsUiText } from './CmsUiText'
import { cmsText } from './cmsText'

export function uiText(key: keyof CmsUiText, values?: { nextRun: string }): string {
  const config = loadVeratagAdminConfig()
  return cmsText[key].replace(/\{\{(\w+)\}\}/g, (_match: string, name: string) => {
    switch (name) {
      case 'cms':
        return config.cmsDisplayName
      case 'kind':
        return config.kindWord
      case 'site':
        return `${config.cmsDisplayName} site`
      case 'nextRun':
        if (key === 'latestPullNextRun' && values !== undefined) return values.nextRun
        break
    }
    throw new Error(`Invalid UI text substitution: ${key}.${name}`)
  })
}
