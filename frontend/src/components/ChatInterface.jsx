import {useState, useEffect} from "react"
import {useNavigate} from "react-router-dom";
import { BounceLoader } from 'react-spinners';
import ReactMarkdown from 'react-markdown';
import { useApi } from "../utils/WebHook.js";



function ChatInterface(){
    const navigate = useNavigate()
    const [question,setQuestion]=useState('Enter your question:')
    const [isLoading,setIsLoading]=useState(false)
    const [error,setError]=useState(null)
    const [jobId,setJobId]=useState(null)
    const [jobStatus,setJobStatus]=useState(null)
    const [answer,setAnswer]=useState(null)
    const [quota,setQuota]=useState(null)
    const {makeRequest} = useApi()


    
    useEffect(() => {
        fetchQuota()
    }, []);


    //now we will define the useeffect that will run when job_id or status changes
    useEffect(()=>{
        let pollInterval;
         

        if (jobId&& jobStatus=="processing"|| jobStatus === "pending"){//may be some problem here 
            pollInterval= setInterval(()=>{
                pollJobStatus(jobId)
            },3000)
        }
        return ()=>{
            
            if (pollInterval){
                
                clearInterval(pollInterval)
            }
        }


    }
    ,[jobId,jobStatus])



const fetchQuota = async () => {
    try {
        const data = await makeRequest("quota2",{
                method:"Get"}
                )
                
        // FIX: Change 'response' to 'data' here
        console.log("Quota data:", data);

        setQuota({
            quota_remaining: data.quota_remaining,
            //last_reset_date: data.last_reset_date
        })
    } catch (err) {
        console.error("Quota fetch error:", err)
        setQuota({
            quota_remaining: 0,
            last_reset_date: new Date().toISOString()
        })
    }
}
    



    //this function is responsible for generating job for the task
    const generateAnswer= async(e)=>{
        e.preventDefault();
        setIsLoading(true)
        setError(null)
        try{
            const response= await makeRequest("chat",{
                method:"Post",
                body: JSON.stringify({ message: question })
            }
            )
            
            const {job_id,status}=response
            setJobId(job_id)
            setJobStatus(status)


        }
        catch(e){
            setIsLoading(false)
            setError(`Failed to generate answer: ${e.message}`)
        }
    }

    //this function will be responsible for periodically checking status of job
    const pollJobStatus= async (id)=>{
        try{
            const response = await makeRequest(`${id}`)

            const {status,job_id,error : jobError} = response
            setJobStatus(status)

            if (status=="completed" && job_id){
                fetchStory(job_id)
            } else if ( status=="failed" || jobError){
                setError(jobError||"FAILED TO GENERATE ANSWER")
                setIsLoading(false)
            }

        }
        catch(e){
                if (e.response?.status !== 404) {
                    setError(`Failed to check story status: ${e.message}`)
                    setIsLoading(false)
            }
        }
    }
    //now fetchStory function
    const fetchStory= async(id) =>{
            const response= await makeRequest(`${id}/complete`)
            setIsLoading(false)
            setAnswer(response.ai_message)
            
    }

    const getNextResetTime = () => {
        if (!quota?.last_reset_data) return null
        const resetDate = new Date(quota.last_reset_data)
        resetDate.setHours(resetDate.getHours() + 24)
        return resetDate
    }



    return(
                
        <div className='main-container'>

            <div className="quota-display">
            <p>Attempts remaining today: {quota?.quota_remaining || 0}</p>
            {quota?.quota_remaining === 0 /*&& (
                <p>Next reset: {getNextResetTime()?.toLocaleString()}</p>
            )*/}
        </div>


            <form className='form'>
                <input className='form-input' type='text' value={question} onChange={(e)=>setQuestion(e.target.value)}/>
                <div className='button-container'>
                    <button className='form-button' type='submit'onClick={generateAnswer}>Enter</button>
                </div>
            </form>

            {isLoading && (
                <div className='loader-container'>
                    <BounceLoader color="#3498db" />
                </div>
            )}

            {answer && ( 
            <div className="results-container">
                <div className="results-answer">
                    <h2>Answer:</h2>
                    <ReactMarkdown>{answer}</ReactMarkdown>
                </div>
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

export default ChatInterface;