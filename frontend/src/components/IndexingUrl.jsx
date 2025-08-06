import { useState } from 'react';
import { BounceLoader } from 'react-spinners';
import { useNavigate } from 'react-router-dom'
import { useApi } from "../utils/WebHook.js";




function IndexingUrl(){
    
    const navigate=useNavigate()
    const [url,setUrl]=useState("enter url here:")
    const [isLoading,setIsLoading]=useState(false)
    const [error,setError]=useState(null)
    const {makeRequest} = useApi()


    const HandleIndexing= async(e)=>{
        e.preventDefault();
        try{
           
            setIsLoading(true)
            const response= await makeRequest("index",{
                method:"Post",
                body:JSON.stringify({url:url})
                })
                console.log(response)
            setUrl("")
            setIsLoading(false)
            navigate("/async_chat")}
        catch(e){
            setIsLoading(false)
            setError(`Failed to index url: ${e.message}`)
        }
    }




    return(
        
        <div className='main-container'>
            <form className='form'>
                <input className='form-input' type='text' value={url} onChange={(e)=>setUrl(e.target.value)}/>
                <div className='button-container'>
                    <button className='form-button' type='submit'onClick={HandleIndexing}>Indexing </button>
                </div>
            </form>

            {isLoading && (
                <div className='loader-container'>
                    <BounceLoader color="#3498db" />
                </div>
            )}

            {error && (
                <div className='error-message'>
                    <p>{error}</p>
                </div>
            )}

        </div>
    )
}
export default IndexingUrl;

