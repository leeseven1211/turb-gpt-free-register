import '../styles/index.css';
import { createApp } from 'vue';
import App, { type InitialAuthMode } from './App.vue';

const root = document.getElementById('app');
if (!root) throw new Error('找不到控制台根挂载节点 #app');

const rawMode = root.dataset.authMode;
const initialAuthMode: InitialAuthMode =
  rawMode === 'login' ? 'login' : rawMode === 'console' ? 'console' : 'auto';

createApp(App, {
  initialAuthMode,
  nextUrl: root.dataset.nextUrl || '/',
  initialLoginError: root.dataset.loginError || '',
  loginUrl: root.dataset.loginUrl || '/login',
}).mount(root);
