import { apiClient } from './client';
export type Option={id:string;option_value:string;option_label:string};
export type Question={id:string;display_order:number;question_type:string;prompt_text:string;help_text?:string|null;is_required:boolean;config:Record<string,any>;options:Option[]};
export type Progress={total_questions:number;current_question_order:number;is_complete:boolean;next_question?:Question|null};
export async function getNextQuestion(){const {data}=await apiClient.get<Progress>('/questionnaire/next');return data;}
export async function submitAnswer(question_id:string,answer_value:any,answer_text_other?:string){const {data}=await apiClient.post('/questionnaire/answer',{question_id,answer_value,answer_text_other});return data as {accepted:boolean;next_question?:Question|null;is_complete:boolean};}
