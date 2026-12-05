import {mockData} from './mockData.js';
export const isMock=import.meta.env.VITE_USE_MOCK !== 'false';
export async function getRecommendations(file){
 if(isMock){await new Promise(r=>setTimeout(r,700));return mockData;}
 const form=new FormData();form.append('resume',file);
 const response=await fetch(`${import.meta.env.VITE_API_URL || '/api'}/recommendations`,{method:'POST',body:form});
 if(!response.ok)throw new Error(`Request failed (${response.status}). Check your backend and PDF.`);
 const data=await response.json();if(!Array.isArray(data.recommendations))throw new Error('Unexpected backend response.');return data;
}
