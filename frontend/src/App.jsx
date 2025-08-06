import {Routes, Route} from "react-router-dom"
import './App.css'
import IndexingUrl from "./components/IndexingUrl.jsx"
import {Layout} from "./components/Layout.jsx"
import ChatInterface from "./components/ChatInterface.jsx"
import History from "./components/History.jsx"
import ClerkProviderWithRoutes from "./auth/ClerkProviderWithRoutes.jsx"
import { AuthenticationPage } from "./auth/AuthenticationPage.jsx"
import {SignIn, SignUp, SignedIn, SignedOut} from "@clerk/clerk-react"



function App() {

  return (
  <ClerkProviderWithRoutes>
      <Routes>
        <Route path="/sign-in/*" element={<SignIn routing="path" path="/sign-in" />} />
        <Route path="/sign-up/*" element={<SignUp routing="path" path="/sign-up/"/>} />
      <Route element={<Layout/>}>
        <Route path="/" element={<IndexingUrl/>}></Route>
        <Route path="/async_chat" element={<ChatInterface/>}></Route>
        <Route path="/history" element={<History/>}></Route>
    
    </Route>
  </Routes> 

  </ClerkProviderWithRoutes>
  )
}

export default App
