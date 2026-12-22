import { BRANCH, REPO } from '../config'
import type { Sources } from './types'

export interface SourceLink {
  kind: 'steam' | 'nexus' | 'github'
  url: string
}

const NEXUS_URL = /^https:\/\/www\.nexusmods\.com\/[^\s]*$/
const GH_REPO = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/

/** Build outbound links only from validated fields. */
export function sourceLinks(s?: Sources): SourceLink[] {
  const out: SourceLink[] = []
  const steam = s?.steamWorkshop?.publishedFileId
  if (typeof steam === 'string' && /^\d{1,20}$/.test(steam)) {
    out.push({ kind: 'steam', url: `https://steamcommunity.com/sharedfiles/filedetails/?id=${steam}` })
  }
  const nx = s?.nexus
  if (nx) {
    if (typeof nx.url === 'string' && NEXUS_URL.test(nx.url)) out.push({ kind: 'nexus', url: nx.url })
    else if (typeof nx.modId === 'string' && /^\d{1,20}$/.test(nx.modId)) {
      out.push({ kind: 'nexus', url: `https://www.nexusmods.com/slaythespire2/mods/${nx.modId}` })
    }
  }
  const gh = s?.github?.repository
  if (typeof gh === 'string' && GH_REPO.test(gh) && !gh.includes('..')) {
    out.push({ kind: 'github', url: `https://github.com/${gh}` })
  }
  return out
}

const RELEASES = /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/releases(\/[^\s?#]*)?$/

/** A release page is only linked when it is a GitHub releases page; anything else is not shown as a link. */
export function releaseLink(url?: string): string | undefined {
  return typeof url === 'string' && url.length <= 300 && !url.includes('..') && RELEASES.test(url) ? url : undefined
}

const repoUrl = `https://github.com/${REPO}`
export const links = {
  repo: repoUrl,
  editRegistry: `${repoUrl}/edit/${BRANCH}/registry.json`,
  contributing: `${repoUrl}/blob/${BRANCH}/CONTRIBUTING.md`,
  pullRequests: `${repoUrl}/pulls`,
  forkGuide: 'https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request-from-a-fork',
}
