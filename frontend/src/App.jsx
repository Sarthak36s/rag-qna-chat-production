
import './App.css'

import {SignIn, SignUp, SignedIn, SignedOut} from "@clerk/clerk-react"
import LandingPage from "./components/LandingPage.jsx"
import ChatInterface from './components/ChatInterface.jsx'


function App() {

  return (
    <>
       <SignedIn>
        <ChatInterface />
      </SignedIn>
      <SignedOut>
        <LandingPage />
      </SignedOut>

  </>
  )
}

export default App
