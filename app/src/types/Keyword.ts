export interface Keyword {
  id: string;
  keyword: string;
  descriptions: string[];
  key_desc?: string[];
  summary?: string;
  details?: string;
  ref_id: string[];
  q_ref_id: string[];
  types: string[];
  scores: Array<string | number>;
  era?: string[];
  sub_era?: string[];
  det_era?: string[];
  years?: string;
  era_script?: string[];
}
