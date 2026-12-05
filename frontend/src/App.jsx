import {useState} from 'react';
import Navbar from './components/Navbar.jsx';
import Hero from './components/Hero.jsx';
import Categories from './components/Categories.jsx';
import ResumeUpload from './components/ResumeUpload.jsx';
import Recommendations from './components/Recommendations.jsx';
import Chatbot from './components/Chatbot.jsx';
import Footer from './components/Footer.jsx';
import './App.css';
export default function App(){const [data,setData]=useState(null),[category,setCategory]=useState('');function select(name){setCategory(name);document.getElementById('match').scrollIntoView({behavior:'smooth'});}function result(value){setData(value);requestAnimationFrame(()=>document.getElementById('results')?.scrollIntoView({behavior:'smooth'}));}return <><Navbar/><main><Hero/><Categories onSelect={select}/><ResumeUpload category={category} onResult={result}/><Recommendations data={data}/></main><Footer/><Chatbot/></>}
