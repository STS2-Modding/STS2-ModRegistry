export type LocalizedText = Record<string, string>
export type Category = string
export type SyncPolicy = string
export type Severity = 'critical' | 'recommended' | 'optional'

export interface Sources {
  steamWorkshop?: { publishedFileId?: string; url?: string }
  nexus?: { modId?: string; url?: string }
  github?: { repository?: string }
}

/** How sure the category is. A missing value means confirmed: older entries were all checked by hand. */
export type Classification = 'confirmed' | 'inferred' | 'unverified'

export interface Mod {
  /** The registry's own id for this entry. Older entries use the MOD's manifest id here; see manifestIds. */
  id: string
  classification?: Classification | string
  /** The ids in the MOD's own manifest. null: not known. Missing: an older entry whose id is the manifest id. */
  manifestIds?: string[] | null
  manifestSource?: 'installed' | 'repository' | string
  /** How sure the manifest ids are, apart from how sure the category is. */
  manifestStatus?: Classification | string
  /** Who chose the category: a person (missing on a confirmed entry), an AI, or word rules. */
  classifiedBy?: 'human' | 'ai' | 'rules' | string
  confidence?: 'high' | 'medium' | string
  secondaryCategories?: Category[]
  /** An AI's proposal for syncPolicy. It is never used as one. */
  suggestedSyncPolicy?: SyncPolicy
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
