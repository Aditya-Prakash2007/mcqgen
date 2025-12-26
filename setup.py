# if wants to install local package in my virtual Environment
from setuptools import find_packages,setup

setup(
    name='mcqgenrator',
    version='0.0.1',
    author='aadii',
    author_email='adityaprakash91111@gmail.com',
    install_requires=["openai","langchain","streamlit","python-dotenv","PyPDF2"],
    packages=find_packages()
)