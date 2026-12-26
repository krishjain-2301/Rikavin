export interface Technique {
  id: string;
  name: string;
  tactics?: string[];
  description?: string;
  threshold?: number;
  score: number;
  hit?: boolean;
}

export interface SentencePrediction {
  sentence: string;
  techniques: Technique[];
}

export interface TacticGroup {
  id: string;
  techniques: Technique[];
}

export interface PredictResponse {
  n_sentences: number;
  sentences: SentencePrediction[];
  techniques: Technique[];
  tactics: TacticGroup[];
  global_threshold?: number;
}

export interface Health {
  status: string;
  techniques?: number;
  device?: string;
  detail?: string;
}
