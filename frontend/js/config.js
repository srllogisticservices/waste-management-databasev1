const devPorts = new Set(['5173', '5500', '8000', '']);
const isLocalDev = window.location.hostname === 'localhost'
  || window.location.hostname === '127.0.0.1';
const useRemoteApi = isLocalDev && devPorts.has(window.location.port)
  && window.location.port !== '8000';

const API_BASE = useRemoteApi
  ? 'http://127.0.0.1:8000/api'
  : `${window.location.origin}/api`;
