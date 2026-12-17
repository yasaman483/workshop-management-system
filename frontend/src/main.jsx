import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './styles.css';
import './desktop.css';
// Loaded last so the scoped workshop dashboard rules win over the legacy
// .brand/.primary/.secondary/.card declarations above.
import './manager-portal.css';

createRoot(document.getElementById('root')).render(<App />);
