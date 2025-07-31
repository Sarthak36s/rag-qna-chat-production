import {useState, useEffect} from "react"
import {useNavigate} from "react-router-dom";
import { api } from "../util.js";
import { BounceLoader } from 'react-spinners';
import ReactMarkdown from 'react-markdown';



function ChatInterface(){
    const navigate = useNavigate()
    const [question,setQuestion]=useState('Enter your question:')
    const [isLoading,setIsLoading]=useState(false)
    const [error,setError]=useState(null)
    const [jobId,setJobId]=useState(null)
    const [jobStatus,setJobStatus]=useState(null)
    const [answer,setAnswer]=useState(null)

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
                console.log(`🛑 Clearing polling interval for jobId: ${jobId}`)
                clearInterval(pollInterval)
            }
        }


    }
    ,[jobId,jobStatus])


    //this function is responsible for generating job for the task
    const generateAnswer= async(e)=>{
        e.preventDefault();
        setIsLoading(true)
        setError(null)
        try{
            const response= await api.post("/answer/chat",{message:question})
            const {job_id,status}=response.data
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
            const response = await api.get(`/answer/${id}`)
            const {status,job_id,error : jobError} = response.data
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
            const response= await api.get(`/answer/${id}/complete`)
            setIsLoading(false)
            setAnswer(response.data.ai_message)
            
        

    }


    return(
                
        <div className='main-container'>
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