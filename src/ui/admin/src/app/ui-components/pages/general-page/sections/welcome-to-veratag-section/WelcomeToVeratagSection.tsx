import { uiText } from '../../../../../ui-text/formatUiText'
import { loadVeratagAdminConfig } from '../../../../../config/loadVeratagAdminConfig'

export function WelcomeToVeratagSection() {
  const config = loadVeratagAdminConfig()
  const username =
    config.currentUserDisplayName.trim() === '' ? 'there' : config.currentUserDisplayName.trim()

  return (
    <section className="veratag-panel">
      <div className="veratag-panel__header">
        <h1 className="veratag-panel__title">Hey {username}, welcome to vera[tag]!</h1>
      </div>

      <div className="veratag-panel__body">
        <p className="veratag-panel__text">{uiText('welcomeIntro')}</p>
        <span className="veratag-stat-list__label">{uiText('welcomeHowTitle')}</span>
        <p className="veratag-panel__text">
          {uiText('welcomeConnect')} {uiText('welcomePullPush')}
        </p>

        <p className="veratag-panel__text">{uiText('welcomeVisitor')}</p>
      </div>
    </section>
  )
}
