import './app.css'
import App from './App.jsx'
import { createRoot } from 'react-dom/client';
import { StrictMode } from 'react';
import ClerkProviderWithRoutes from './auth/ClerkProviderWithRoutes.jsx';



createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ClerkProviderWithRoutes>
        <App />
    </ClerkProviderWithRoutes>
  </StrictMode>
);