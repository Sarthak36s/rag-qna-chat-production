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

    const [answer,setAnswer]=useState(null)
    const [documents,setDocuments]=useState(null)
    const [quota,setQuota]=useState(null)
    const {makeRequest} = useApi()


    
    useEffect(() => {
        fetchQuota()
    }, []);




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

    const generateAnswer = async (e) => {
        setAnswer('');
        setIsLoading(true);
        e.preventDefault();

        if (!question.trim()){
            setIsLoading(false) 
            return;
             
        }


        const websocket = new WebSocket('ws://localhost:8000/api/async_chat');


        websocket.onopen = () => {
            websocket.send(question);
        }

        websocket.onmessage = (event) => {
            console.log("Received event: ", event.data);
            const data = JSON.parse(event.data);
            if (data.event_type == 'on_retriever_end') {
                setDocuments(data.content);
            } else if (data.event_type == 'on_chat_model_stream') {
                setTimeout(() => {
                    setAnswer(prev => prev + data.content);
                }, 400)
            }
        }

        websocket.onclose = (event) => {
            setIsLoading(false);
        }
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