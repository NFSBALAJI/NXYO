# Remaining part for project (Phase 1 )

## LLM implementation
- Implement a new temrminology node to translate terminology properly.
- Setup conversation history upto 2 questions and repsonses. (How can we include session summary)
- Improve all prompts to optimize tokens.
- Update clarification system to work with websocket.
- no final answer node.

## User management
- setup users table in database.
- Setup login api to accept username & passowrd.
- setup jwt validation for fast api backend for both http & websocket.
- Create connection pool and agent pool at user level.
- Update backend to suport user and admin role.
- Setup encrypted passwords inside the code to maintain schema -> password mapping.

## Code menagement
- Add more documentation about how to run application.
- Make python side code more modular.
- Setup master and release branches to maintain releases.
- handle issues in front end code.
- Include copy button into responses.

## Operational implmentation
- Write test suite to make sure the basics like connection / cache management work.
- Remove unnecessary code.
- Setup proper logging for application.
- Create new admin dashaboard to create user and monitor applcaition like logs and connection status.
- Setup logging for Gpt4.1 model with openai.
- setup application in docker.
- Setup nginx inside docker to do load balancing.
- Raise ticket to jira directly


## Future Scope (Phase 2)
- Role based access controlled with more granular roles.
- Sending reports/responses on mail
- Consider running directly on tables.
