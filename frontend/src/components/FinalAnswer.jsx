import React, { useState } from "react";

function FinalAnswer(){
    const [answer,setAnswer]=useState(null)
    const [jobId,setJobId]=useState(null)
    const getAnswer=async(id)=>{
        const response = await api.get(`/app/${id}/complete`)
    }


    return(
            <div className="results-container">
                <div className="results-answer">
                    //</div><h2>Answer:</h2>
                    <ReactMarkdown>{answer}</ReactMarkdown>
                </div>
    )

}

export default FinalAnswer;