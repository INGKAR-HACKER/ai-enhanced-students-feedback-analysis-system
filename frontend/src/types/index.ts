export type Role='student'|'teacher'|'admin';
export interface User {id:string;name:string;email:string;role:Role;active:boolean;bio:string;theme:'light'|'dark'|'system';language:'en'|'ru'|'kk';is_seed:boolean}
export type Data=Record<string,any>;
