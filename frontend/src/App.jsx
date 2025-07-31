import {Routes, Route} from "react-router-dom"
import './App.css'
import IndexingUrl from "./components/IndexingUrl.jsx"
import Layout from "./components/Layout.jsx"
import ChatInterface from "./components/ChatInterface.jsx"
import History from "./components/History.jsx"
import ClerkProviderWithRoutes from "./auth/ClerkProviderWithRoutes.jsx"
import { AuthenticationPage } from "./auth/AuthenticationPage.jsx"



function App() {

  return (
  <ClerkProviderWithRoutes>
  <Routes>
      <Route path="/sign-in/*" element={<AuthenticationPage />} />
      <Route path="/sign-up" element={<AuthenticationPage />} />

      <Route element={<Layout/>}>
        <Route path="/" element={<IndexingUrl/>}></Route>
        <Route path="/chat" element={<ChatInterface/>}></Route>
        <Route path="/history" element={<History/>}></Route>
    
    </Route>
  </Routes> 

  </ClerkProviderWithRoutes>
  )
}

export default App
