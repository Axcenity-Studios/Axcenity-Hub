# 1. What I Misjudged

One of the things I misjudged when developing Axcenity Hub was working with GitHub and some of its complexities. GitHub itself actually worked quite well, but AI had a fundamentally difficult time figuring out how to explain or present GitHub integration in a way that would be easy for me to understand as a developer.

OAuth was fairly straightforward, even more so than with other platforms such as Google. Google is more account-friendly, but its documentation, from what I found, can be difficult to digest and understand. I chose GitHub primarily because of its broad feature set and relatively easy-to-integrate environment.

API rate limits were also something I did not fully understand at the beginning. GitHub applies API rate limits based on individual application and authentication contexts rather than simply treating the entire website or organization as one unit. This means an individual application could reach its API limit without necessarily affecting the entire site.

I also slightly misjudged the Cloudflare and SMTP implementations. Both required domains, which I now have, but I did not have them at the beginning of the project. I knew a domain would be necessary for the site's base implementation. However, I was able to work around this by acquiring a domain, testing Cloudflare, and making sure the tunneling and routing were working properly.

This helped address one of my original concerns:

> "API requests will be monitored and rate limited individually per user before GitHub's official usage caps."

It also helped answer one of the questions that might be brought up:

> "GitHub OAuth scope and private repository permissions."

# 2. Overriding Claude

There were a few occasions when I felt I needed to override Claude. Most of these situations came down to presentation.

Claude and I were generally able to reach a shared understanding of what I wanted to accomplish with the site's pages. Examples include the looping video, animations demonstrating the terrain toolset, and matching the existing Toolbox style rather than reinventing an entirely new design.

Another instance where I overrode Claude was with the light theme. In my opinion, the theme did not look particularly presentable. The dark theme looked much more professional and appealing, so I asked Claude to continue refining some of its details to make it easier to look at.

One of the more foundational things I instructed Claude to do was make API key management easier. As a site administrator, I want to be able to quickly and easily manage my API keys through the website rather than having to modify a `.env` file. This allows me to make changes more efficiently while also providing me with a set of tools for testing external services and API integrations.

**Sources:** `PROMPTS.md`, lines 523–532, 3675–3686, and 35–38.

# 3. My Least Confident Area

I think the area of my application that I am least confident in is still the GitHub integration.

Although I was able to accomplish a substantial amount of work in this section, I realized that achieving the scope I originally envisioned would likely take considerably more time.

My intention was to make it possible for users to easily share their repositories, collaborate efficiently, and work together on developing my engine. What I realized is that there are a lot of moving parts that need to work together to make this possible. Most of the underlying functionality is already there, but there is still room for improvement.

If I had more time, I would likely focus on making synchronization between the website, my engine, and GitHub much easier. I would also polish the overall presentation of public repositories and games, while making it easier for users to distribute their games through my platform, which is currently not available.

# 4. Then and Now

Pretty much everything I do now is different from how I used to approach development.

Originally, with my first project, I would send Claude single-message prompts assigning it tasks with very little guidance. I had no established plan or shared understanding between myself and the agent about how development should proceed.

When I started using skills, such as the Grill-me skill in Thoughtronix, I still did not push back on the agent as much as I do now. This often resulted in massive development plans. For example, my account management and security section in Thoughtronix, although successful, far exceeded the scope I originally intended. This led to multiple lengthy development phases for implementing features such as two-factor authentication (2FA) and other security improvements.

Now, I am much more deliberate about how I approach planning. I make sure to provide Claude with the full context of the application, including what I want it to look like, my boundaries for development, and any additional development gates it needs to fulfill before moving forward.

This has made my development process much more structured and has helped me maintain better control over the direction and scope of my projects.

Markdown was formatted using ChatGPT all text and thought written in this document is otherwise entirely humanly generated.