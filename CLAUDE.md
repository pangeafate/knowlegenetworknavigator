
1. Never write code before writing failing test first - follow TDD  
2. Follow context-aware file size guidelines defined in 00_IMPLEMENTATION/CODEBASE_STRUCTURE.md - prioritize architectural concerns over arbitrary line limits
3. Maintain clear layer boundaries
4. Always use appropriate agents and run them in parallel (even same name agents) to speed up the work
5. Use Sentry MCP for local debugging
6. Before building any feature - check  PROJECT_ROADMAP.md (look for it if doesn’t exist - create it), then create the name and number (ID of the sprint) in the project roadmap in the following way “SP_ID_what is being done.md”, for example if the sprint is about PostgreSQL to Supabase migration and it it sprint number 5 in the roadmap, you name it “SP_005_PostgreSQL_to_Supabase_migration“. Then create the sprint plan in the 00_IMPLEMENTATION >> SPRINTS folder, and name it in the same way it is listed in the PROJECT_ROADMAP - 
	1. This sprint plan should exactly describe what you are going to implement in plain english and without code. Use charts or illustrations where necessary. 
	2. After creating the SP- file list it in the PROGRESS. md (only condensed description of the Sprint needs to be included)
	3. After having implemented the SP update the PROGRESS.md PROJECT_ROADMAP.md FEATURE_LIST.md and USER_STORIES.md. Use appropriate agent.
	4. If the work on the sprint will produce more than 1 file - create a “SP_ID_what is being done” folder under SPRINTS folder and put all files there
7. IMPORTANT: ALWAYS USE A DEDICATED SUB AGENT WHEN YOU WANT TO USE MCP, AND THEN FROM SUB AGENT PUSH ONLY RELEVANT INFORMATION TO THE MAIN AGENT
8. IMPORTANT: Never use mock data for the databases
9. IMPORTANT: Dont use Docker in development. If must use - ALWAYS approve with the user