# Your interview checklist

Eight questions an interviewer is likely to ask about a project like this. At the end of each module, fill in the rows that module covers, **from your own build**: the file that does it, what you saw in a done check, and one number from the steps under a reply or from LangSmith. By the end of Module 6, this page is your script.

Page 01 copies this file into your `FinnacleDesk` project; fill it in there. Git saves it with your work, and the starters never overwrite it.

Some answers come from what **you** built, and some from the full FinnacleDesk your facilitator shows. Say which is which: "I built the claims tool; the full version adds an allow-list of tools" is a strong, honest answer.

| # | The question | Modules that give you the answer | What to point to |
|---|---|---|---|
| 1 | Walk me through your architecture. Why this many parts? | 1, 3a, 3b, 6 | The chat page, the server, `handle()`, the agent and its tools; what you would not add, and why |
| 2 | How do you know the AI's answer is right? | 2, 6 | The rule ID quoted from the search; the code that removes a made-up rule ID; your evals |
| 3 | What is the agent not allowed to do, and how is that enforced? | 3a, 3b, 4, 5 | The claims tool with no employee-ID input; the refusal before any AI call; the 4-call limit; the code deciding the claim; the manager's approval |
| 4 | What happens when the model's API fails or limits you? | 1 | Three tries with a growing wait, then an apology; the Wi-Fi done check |
| 5 | What data goes to the model, and should it? | 1, 3a | Made-up data only; keys in `.env`; the asker never taken from the message |
| 6 | Which data structure or algorithm does your system rely on, and why? | 2, 3b, 4, 5 | See the table below |
| 7 | What does one answer cost, and how slow is it? | 1 to 4, 6 | The tokens and seconds under a reply; the cost in LangSmith; why Module 3b needs two or three AI calls; the cost and latency lines in your eval report |
| 8 | What did you build, and how did you work? | All | Your Git tags; the piece you built in each module and what was given; Kiro's notes in `guide-history`; one Kiro recommendation you rejected, and why |

## The data structures and algorithms in your build (question 6)

| Module | Where | What it is | Why it matters |
|---|---|---|---|
| 1 | The retries | A wait that doubles each time (exponential backoff) | Gives a busy service room to recover |
| 2 | The handbook search | Vectors compared by similarity; the best k kept (top-k) | Finds meaning, not matching words |
| 2 | The rule-ID check | A set of the IDs the search returned | Membership is checked in one step, however many rules there are |
| 3b | The agent | A graph: a model step, a tool step, and an edge that checks the limits | The path is fixed and testable; it can't loop forever |
| 3b | The guard | A pattern match on staff IDs, before any AI call | No wording can reach the model with someone else's ID |
| 4 | The rule card | A decision table, read from a file | A limit changes without a code change |
| 4 | The duplicate check | A set of (vendor, date) pairs from the employee's earlier claims | Each duplicate check is one lookup, however many claims there are |
| 5 | The claim's life | A state machine: waiting, then approved or rejected | No claim can skip a step or go back |
| 5 | Exactly once | One conditional update, with a signature (a hash) on the link | The first click wins; a changed link is refused |

## Your notes

For each question, write two or three sentences in your own words, with one real number or file name from your build.

1.
Firstly, the guard.py check if any diffent ids are present in the query and only lets it pass if no other id other that the user is mentioned
After that, the desk tries to send the query upto 3 times
Next, The AI model call decide to use which tool to use RAG or MCP 
Next, the output is displayed with token and projectory used
evals/scenarious are set in scenarious.yml which are tested buy using replayed gemini calls 

2.
We can check if the AI's answer is right by cross checking with the given "finance-policy"

3.
The AI model is not allowed to show data of an unspecified ID to user, this is done as The tool takes no inputs at all. It reads who is asking from _meta. 
Aditionally, The Model should not show claims of and diffrent staff id
this is done by the guard.py that runs before the agent call and 
The model is not allowed to approve/reject any claims raised to manager, Only the manager can do it

4. 
If the Model API or gemini API fails, the software sends the same request upto 3 times, and returns a "I apologize, but I'm having trouble connecting right now. Please try again in a moment." message
The AI is not able to make decision about the approval of claims(its task is to analyse/scan the image of reciept). All approval rules and exception are written in code to ensure no hallucination and determistic

5.
only the made up data(expense policies, employees claims and id data) goes to the AI model, keys in .env are are not included in it 

6.
The software uses chroma that has vectors as data structure.
We use vectors as it provides faster similarity checking ensuring, small lookup times
it also used graph(langraph) :a model step, a tool step, and an edge that checks the limits, we can check it using the langsmith site
we also used dictonary for storing the (vendor,dates) pair from previous claims which are then compared with uploaded vendor and dates for duplication checking
We used HMAC with SHA 256 for hashing and esuring security for approve/reject claim options for the manager

7.
one question costs around 50-100 tokens(It depends on the question)
Eg "what is finnacle desk" Cost: 95 tokens
Eg "Say Hello In 3 laguages" Cost: 55 tokens
the above is for basic handbook checking

now as the complexity of the code increased the number of token increased
in my case of image scan
the input tokens were 8-10x the output tokens

but this still is case sensitive as if the scenario of deciding which tools the output tokens might fluctuate

For running the evals in scenario.yaml
 16 AI calls, 16752 input and 1598 output tokens in total and $0.0090 cost.


8.
In Module 1, We implemented gemini_call function using Kuro as The given skeletal code was missing the main fuction to give gemini api calls. 

In Module 2, we implemented a RAG system that includes the given financial policy handbook. The previous system didnot have context of the handbook/policies. I used chroma database for RAG

In Module 3, we implemented MCP tools and created a tool shows the expense claim status of the specified employee id, the userId is authenticated and only if the requested data of the claims matches the user. The AI model is independtly able to determine which tool to use 

In Module 4, we implemented aprroval of claim request using images of reciepts
we used an ai call just to scan the image, the output being processed with python code to aprrove or raise it to manager

In module 5, we implemented approve/reject options of claims for the manager. We impelemented hmac with sha512 for security of the links

in module 6, we implemented 2 scenarios for evals(normal and posioned receipt), also checked that evaluations ran succesfully in the git actions tab