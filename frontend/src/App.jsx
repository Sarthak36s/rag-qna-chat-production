import {Routes, Route} from "react-router-dom"
import './App.css'
import IndexingUrl from "./components/IndexingUrl.jsx"
import Layout from "./components/Layout.jsx"
import ChatInterface from "./components/ChatInterface.jsx"
import History from "./components/History.jsx"



function App() {

  return (
  <Routes>
    <Route element={<Layout/>}>
      <Route path="/" element={<IndexingUrl/>}></Route>
      <Route path="/chat" element={<ChatInterface/>}></Route>
      <Route path="/history" element={<History/>}></Route>
    
    </Route>
  </Routes> 

  
  )
}

export default App
