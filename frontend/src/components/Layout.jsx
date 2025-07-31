
import {Outlet, Link} from "react-router-dom"

function Layout(){
    return(
    
    <div className="app-layout">
        <header className="app-header">
             <div className="header-content">
                <h1>RAG QnA</h1>
                <nav>
                    <Link to="/">Home</Link>
                    <Link to="/history">History</Link>
                </nav>

             </div>
        </header>
        <main className="app-main">
            <Outlet/>

        </main>
    </div>
    
    )
}

export default Layout;