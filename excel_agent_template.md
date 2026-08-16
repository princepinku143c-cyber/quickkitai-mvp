# Excel Agent - Custom Function Template
# Use in Excel Name Manager: Name = HERMES, Refers to = LAMBDA below
# Then cell mein: =HERMES("summarize this row")

=HERMES = LAMBDA(prompt, 
  "CALL_AGENT:" & prompt & " [configure Office Scripts to POST to Hermes API]"
)

# Full setup (Office Scripts TypeScript):
/*
function main(workbook: ExcelScript.Workbook, prompt: string) {
    const url = "http://localhost:4860/api/agent/run";
    const payload = { prompt: prompt };
    // fetch + return agent response
    // Use Power Automate or Office Scripts HTTP
}
*/
