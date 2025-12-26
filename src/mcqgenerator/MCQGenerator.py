import os
import json
import traceback
import pandas as pd
from dotenv import load_dotenv
from src.mcqgenerator.utils import read_file,get_table_data
from src.mcqgenerator.logger import logging

#imporing necessary packages packages from langchain
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_community.callbacks import get_openai_callback
import PyPDF2


# Load environment variables from the .env file
load_dotenv()

# Access the environment variables just like you would with os.environ
KEY=os.getenv("OPENAI_API_KEY")


llm=ChatOpenAI(openai_api_key = KEY,model_name="gpt-4o-mini", temperature=0.7)

template="""
Text:{text}
You are an expert MCQ maker. Given the above text, it is your job to \
create a quiz  of {number} multiple choice questions for {subject} students in {tone} tone. 
Make sure the questions are not repeated and check all the questions to be conforming the text as well.
Make sure to format your response like  RESPONSE_JSON below  and use it as a guide. \
Ensure to make {number} MCQs
### RESPONSE_JSON
{response_json}

"""

quiz_generation_prompt = PromptTemplate(
    input_variables=["text", "number", "subject", "tone", "response_json"],
    template=template)


class QuizChain:
    def __init__(self, prompt, llm, output_key="quiz", verbose=True):
        self.chain = prompt | llm
        self.output_key = output_key
        self.verbose = verbose       

    def invoke(self, inputs):
        # Directly invoke the runnable (no callback here)
        result = self.chain.invoke(inputs)

        if self.verbose:
            print(f"{self.output_key} generated successfully")

        # merge old inputs + new output (for sequential chaining)
        inputs[self.output_key] = result
        return inputs

quiz_chain = QuizChain(
    prompt=quiz_generation_prompt,
    llm=llm,
    output_key="quiz",
    verbose=True
)


template2="""
You are an expert english grammarian and writer. Given a Multiple Choice Quiz for {subject} students.\
You need to evaluate the complexity of the question and give a complete analysis of the quiz. Only use at max 50 words for complexity analysis. 
if the quiz is not at per with the cognitive and analytical abilities of the students,\
update the quiz questions which needs to be changed and change the tone such that it perfectly fits the student abilities
Quiz_MCQs:
{quiz}

Check from an expert English Writer of the above quiz:
"""


quiz_evaluation_prompt=PromptTemplate(input_variables=["subject", "quiz"], template=template2)

review_chain = QuizChain(
    prompt=quiz_evaluation_prompt,
    llm=llm,
    output_key="review",
    verbose=True
)


# This is an Overall Chain where we run the two chains in Sequence
class SequentialQuizChain:
    def __init__(self, chains, output_keys=None, verbose=True):
        self.chains = chains
        self.output_keys = output_keys
        self.verbose = verbose

    def invoke(self, inputs):
        current_inputs = inputs.copy()
        outputs = {}

        for i, chain_obj in enumerate(self.chains):
            key = self.output_keys[i]

            # ✅ Use QuizChain.invoke(), not raw chain
            current_inputs = chain_obj.invoke(current_inputs)

            outputs[key] = current_inputs[key]

            if self.verbose:
                print(f"{key} generated")

        return outputs

    def __call__(self, inputs):
        return self.invoke(inputs)

generate_evaluate_chain = SequentialQuizChain(
    chains=[quiz_chain, review_chain],
    output_keys=["quiz", "review"],
    verbose=True
)
