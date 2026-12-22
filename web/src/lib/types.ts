export type LocalizedText = Record<string, string>
export type Category = string
export type SyncPolicy = string
export type Severity = 'critical' | 'recommended' | 'optional'

export interface Sources {
  steamWorkshop?: { publishedFileId?: string; url?: string }
  nexus?: { modId?: string; url?: string }
  github?: { repository?: string }
}

export interface Mod {
  id: string
  name?: string
  category?: Category
  syncPolicy?: SyncPolicy
  sources?: Sources
  versions?: string | string[]
  reason?: LocalizedText
  verifiedGame?: string[]
}

/** The newest published release of a recommended patch/plugin and what it works with. */
export interface Latest {
  version?: string
  releasePage?: string
  game?: string
  targets?: { id: string; versions?: string }[]
  pluginApi?: string
  severity?: Severity | string
  reason?: LocalizedText
}

export interface Recommendation {
  id: string
  targets?: { id: string; versions?: string }[]
  game?: string
  recommend?: { id?: string; name?: string; kind?: string; versions?: string; sources?: Sources; latest?: Latest }
  severity?: Severity | string
  reason?: LocalizedText
  /** The problem is fixed upstream once any of these MODs is at the given version. */
  fixedIn?: { id: string; versions?: string }[]
}

export interface Registry {
  schema?: number
  updated?: string
  baseLanguage?: string
  mods: Mod[]
  recommendations: Recommendation[]
}
