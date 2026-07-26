# MultiHop-RAG — full comparison report

Test set: 200 questions. Metric: normalized exact match / whole-word containment.

## Overall

| system | overall | comparison_query | inference_query | null_query | temporal_query |
|---|---|---|---|---|---|
| No-tool | **68.0%** | 70.1% | 87.3% | 0.0% | 73.9% |
| Hand-prompted agent | **64.5%** | 46.3% | 90.5% | 83.3% | 45.7% |
| MIPROv2 optimized | **80.0%** | 73.1% | 93.7% | 83.3% | 69.6% |

## Where optimization moved the needle (vs hand-prompted agent)

- Questions optimized got right that the agent baseline got wrong: **42**
- Questions optimized got wrong that the agent baseline got right: **11**
- Net gain: **+31** questions
- Questions all three systems missed: **20**

## Query-by-query breakdown

✓ = correct, ✗ = wrong. Predictions truncated to 60 chars.

### comparison_query (67 questions)

| # | question | gold | No-tool | Agent | Optimized |
|---|---|---|---|---|---|
| 1 | Does the TechCrunch article on Uber's third-quarter financial performance report a differe | No | ✗ Yes | ✓ No | ✓ No |
| 2 | Does the article from The Verge suggest that Google's influence on the internet's appearan | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 3 | Does the 'Live Science: The Most Interesting Articles' article on the impact of warmer wat | Agree | ✗ Yes | ✓ Agree | ✗ Yes |
| 4 | Do the articles from Sporting News discussing bonuses for 'New users of sportsbooks' and ' | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 5 | Does the TechCrunch article suggest a change in Twitch's subscription revenue split policy | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 6 | Does the TechCrunch article suggest that Sam Bankman-Fried's motivation for alleged fraudu | no | ✓ No | ✗ Insufficient information | ✓ No |
| 7 | Does 'The Sydney Morning Herald' suggest that the Federal Reserve's future interest rate d | no | ✓ No | ✗ Insufficient information | ✓ No |
| 8 | Does the CBSSports.com article suggest that Terry McLaurin's performance was limited to sp | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 9 | Does the Sporting News article suggest that a single defeat for Michigan's football team c | Yes | ✓ Yes | ✓ Yes | ✗ No |
| 10 | Does the TechCrunch article on Meta's moderation bias suggest the same kind of issue affec | no | ✓ No | ✓ No | ✓ No |
| 11 | Does "The Sydney Morning Herald" suggest that the Federal Reserve's potential actions rega | Consistent | ✗ Yes | ✗ Insufficient information | ✗ Insufficient information |
| 12 | Does the Sporting News article claim that the San Francisco 49ers defeated the Seahawks on | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 13 | Does the 'Science News For Students' article suggest that previous hydrogel research exten | no | ✓ No | ✗ Yes | ✗ Yes |
| 14 | Does the 'Sporting News' article on 'Inter Miami premium packages' suggest they are less e | no | ✓ No | ✗ Insufficient information | ✓ No |
| 15 | Did the 'Sporting News' article stating Lionel Messi returned to play for Barcelona after  | no | ✓ No | ✗ Yes | ✓ No |
| 16 | Does the Polygon post focus on outdated series disliked by the authors on each major strea | no | ✓ No | ✓ No | ✓ No |
| 17 | Did the Sporting News article reporting the Dallas Cowboys' defeat to the Seattle Seahawks | no | ✓ No | ✗ Insufficient information | ✓ No |
| 18 | Does the TechCrunch article claim that Google's Gemini has a performance comparable to Ope | superior | ✓ superior to OpenAI's GPT-4 | ✗ Insufficient information | ✗ No |
| 19 | Does the TechCrunch article describing ChatGPT's multifunctional capabilities, such as coo | no | ✗ Yes | ✗ Yes | ✗ Yes |
| 20 | Does the TechCrunch article claim that OpenAI holds a subordinate position in generative A | no | ✓ No | ✗ Insufficient information | ✓ No |
| 21 | Does the Sporting News article suggest that Tyreek Hill may not achieve 2,000-plus receivi | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 22 | Does 'The Guardian' describe 'the match' as a contest of financial disparity between teams | Yes | ✓ Yes | ✗ Insufficient information | ✗ Insufficient information |
| 23 | Do both TechCrunch articles suggest that social media companies, excluding Twitter (not ca | no | ✗ Yes | ✗ Yes | ✗ Yes |
| 24 | Are the discounts mentioned by TechCrunch, which retailers are using to encourage consumer | Yes | ✗ No | ✓ Yes | ✓ Yes |
| 25 | Does 'The Independent - Life and Style' article on Starbucks stores suggest a variation in | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 26 | Does the Sporting News article about Scott McTominay suggest he is the top scorer for Manc | Yes | ✗ No | ✗ No | ✓ Yes |
| 27 | Does the Sporting News article on the Marshall Thundering Herd indicate no change in start | no | ✓ No | ✓ No | ✓ No |
| 28 | Does the Sporting News article about the Marshall Thundering Herd indicate a starting quar | True | ✗ No | ✗ Insufficient information | ✗ Yes |
| 29 | Does 'The Verge' article suggest that Valve is expanding its focus beyond games in its sto | no | ✓ No | ✗ Insufficient information | ✓ No |
| 30 | Does the TechCrunch article on Meta's GDPR compliance concerns suggest the same legal issu | no | ✓ No | ✗ Insufficient information | ✓ No |
| 31 | Does the TechCrunch article on Meta's moderation bias suggest a different kind of issue af | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 32 | Does the Polygon Diablo 4 guide for Sorcerer builds in season 2 provide simplified version | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 33 | Does the Sporting News article claim that Caesars Sportsbook offers a cash-out option for  | Yes | ✓ Yes | ✗ No | ✗ No |
| 34 | Does the Sporting News article suggest a different challenge for Tyreek Hill in achieving  | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 35 | Does the TechCrunch article claim that Google's anticompetitive behavior affects the app d | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 36 | Does "The Sydney Morning Herald" article suggesting that the Federal Reserve is basing int | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 37 | Does the FOX News - Health article attribute the positive impact on well-being and hope to | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 38 | Does the Sporting News article reporting the Dallas Cowboys' victory over the Seattle Seah | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 39 | Does the 'Fortune' article suggest a different perspective on Sam Bankman-Fried's knowledg | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 40 | Does the Wired article suggest that Sony headphones offer the best value in their class du | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 41 | Does the article from Sporting News claim that John "The Best" Mugabi had a perfect boxing | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 42 | Does the TechCrunch article suggest that users are abandoning Snapchat for information on  | no | ✗ Yes | ✗ Yes | ✗ Yes |
| 43 | Does the Polygon article suggest that 'The post' will be regularly updated with new TV ser | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 44 | Do the TechCrunch and Seeking Alpha articles agree on the trend of companies' spending on  | Agree | ✗ Yes | ✗ Yes | ✗ Yes |
| 45 | Does the TechCrunch article claim that "Microsoft's investment in OpenAI" is unspecified,  | no | ✗ Yes | ✗ Insufficient information | ✓ No |
| 46 | Do the 'Fortune' article's views on the flexibility of central bankers in pursuing inflati | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 47 | Does 'The Guardian' article suggest that Manchester United's progression in the Champions  | Yes | ✗ No | ✗ Insufficient information | ✗ No |
| 48 | Does the TechCrunch article suggest the absence of a legislative remedy for AI risks and a | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 49 | Does the TalkSport article suggest that Manchester United needs a long-term blueprint for  | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 50 | Does the 'Sporting News' article on the USA squad mention Johnny Cardoso's inclusion after | Yes | ✗ No | ✗ Insufficient information | ✓ Yes |
| 51 | Does 'The Verge' article suggest that Sam Bankman-Fried set withdrawal permissions based o | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 52 | Does one of the articles from Sporting News suggest that bettors have no betting options,  | no | ✓ No | ✓ No | ✓ No |
| 53 | Does the TechCrunch article claim that Google's anticompetitive behavior affects the app d | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 54 | Does the Sporting News article suggest that Josh Dobbs is producing similar offensive resu | True | ✗ Yes | ✗ Insufficient information | ✗ No |
| 55 | Does the Sporting News article on the Chiefs vs. Packers game report a successful first do | Yes | ✗ No | ✓ Yes | ✗ No |
| 56 | Does 'The Verge' article suggest that Google's deals with companies like Apple are unneces | no | ✗ Yes | ✓ No | ✓ No |
| 57 | Does the Engadget article suggest that the Wonder Flowers in Nintendo's Super Mario Bros.  | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 58 | Does the 'Fortune' article suggest that Denise George was dismissed for her legal actions  | Yes | ✗ No | ✗ No | ✓ Yes |
| 59 | Does the article from The Verge suggest that eBay's fees are identical to Discogs' fees, o | no | ✓ No | ✓ No | ✓ No |
| 60 | Did the 'Sporting News' article about A.J. Dillon's reception for the Chiefs vs. Packers g | no | ✓ No | ✓ No | ✓ No |
| 61 | Do 'The Age' and 'FOX News - Lifestyle' suggest that the actions of parents can lead to ne | Yes | ✓ Yes | ✗ Insufficient information | ✗ Insufficient information |
| 62 | Does the Zee Business article suggest that India's cricket team has secured a spot in the  | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 63 | Does the TechCrunch article suggest that social networks are controlled by large corporati | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 64 | Does the article from The Verge claim that Sam Bankman-Fried did not use FTX customer fund | no | ✗ Yes | ✗ Insufficient information | ✓ No |
| 65 | Does the article from Business Today \| Latest Stock Market And Economy News India suggest | no | ✗ Yes | ✗ Insufficient information | ✗ Yes |
| 66 | Does the TechCrunch article on Israel's tech employees suggest a different scale of impact | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 67 | Do the articles from Sporting News on 'Line Shopping in Sports Betting' and 'NBA Rookie of | Agree | ✗ Yes | ✗ Insufficient information | ✗ Yes |

### inference_query (63 questions)

| # | question | gold | No-tool | Agent | Optimized |
|---|---|---|---|---|---|
| 1 | Which company, recently reviewed by TechCrunch for its 16-inch M3 Max MacBook Pro, is know | Apple | ✓ Apple | ✓ Apple | ✓ Apple |
| 2 | Which company, covered by both Engadget and Polygon, is set to release an updated version  | Valve | ✓ Valve | ✓ Valve | ✗ Steam Deck |
| 3 | Which company, featured in articles from both Wired and Cnbc \| World Business News Leader | Amazon | ✓ Amazon | ✓ Amazon | ✓ Amazon |
| 4 | Which company is being compared to OpenAI's GPT-3.5 on TechCrunch, portrayed as an antagon | Google | ✓ Google | ✓ Google | ✓ Google |
| 5 | What group of people can utilize the options provided by team golf events to place bets on | Bettors | ✓ Sports bettors | ✓ Bettors | ✓ Bettors |
| 6 | Which company is at the center of allegations related to manipulating search results for p | Google | ✓ Google | ✓ Google | ✓ Google |
| 7 | Who is the individual under 30, formerly associated with FTX and Alameda Research, who was | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✗ Gary Wang | ✓ Sam Bankman-Fried |
| 8 | Which company is at the center of concerns from 'The Age' for manipulating search results  | Google | ✓ Google | ✓ Google | ✓ Google |
| 9 | Which company is at the center of an antitrust lawsuit, as reported by The Verge and TechC | Google | ✓ Google | ✓ Google | ✓ Google |
| 10 | Which company is at the center of concerns regarding anticompetitive practices and a lack  | Google | ✓ Google | ✓ Google | ✓ Google |
| 11 | Which company is at the center of various controversies involving antitrust behavior as po | Google | ✓ Google | ✓ Google | ✓ Google |
| 12 | Which individual, who is open about her relationship with Travis Kelce and is capable of e | Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift |
| 13 | Which institution, recently reported by 'The Age' to have raised its main interest rate to | The Federal Reserve | ✓ Federal Reserve | ✓ Federal Reserve | ✓ Federal Reserve |
| 14 | Which company, known for its Kindle lineup that has led the e-reader market for years acco | Amazon | ✓ Amazon | ✓ Amazon | ✓ Amazon |
| 15 | Which company, covered by TechCrunch for not switching to a browser competitor during iPho | Apple | ✗ Google | ✗ Google | ✗ Google |
| 16 | Who is the individual facing a criminal trial on fraud and conspiracy, who also advised an | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 17 | Which company, covered by both The Verge and Engadget, is known for its privacy stance in  | Apple | ✓ Apple | ✗ Epic Games | ✓ Apple |
| 18 | Which company, recently mentioned in articles by 'The Age' and 'TechCrunch', is accused of | Google | ✓ Google | ✓ Google | ✓ Google |
| 19 | Which company, according to Eddy Cue, had no valid alternative for search engine services  | Google | ✓ Google | ✓ Google | ✓ Google |
| 20 | Who is the individual implicated in the FTX collapse, accused of building a cryptocurrency | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 21 | Who is the individual associated with FTX that is claimed to have deceived Paradigm about  | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 22 | Who is the soccer player that, after scoring his first international goals in 2020 and hav | Erling Haaland | ✓ Erling Haaland | ✓ Erling Haaland | ✓ Erling Haaland |
| 23 | Which entity is at the center of addressing concerns from the music industry about a CJEU  | European Commission | ✓ European Commission | ✓ European Commission | ✓ European Commission |
| 24 | Who is the San Francisco 49ers player that has recently been a valuable fantasy football p | Brock Purdy | ✓ Brock Purdy | ✓ Brock Purdy | ✓ Brock Purdy |
| 25 | Who is the pop star that has been rumored to be in a relationship with a Chiefs TE, has pe | Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift |
| 26 | Which institution, mentioned in articles from both 'The Age' and 'The Sydney Morning Heral | The Federal Reserve | ✗ Reserve Bank of Australia | ✗ Reserve Bank of Australia | ✓ Federal Reserve |
| 27 | Who is the individual associated with the rise of artificial intelligence as discussed by  | Sam Altman | ✓ Sam Altman | ✓ Sam Altman | ✓ Sam Altman |
| 28 | What is the common term for the entities that may change their betting lines based on news | Sportsbooks | ✓ Sportsbooks | ✓ sportsbooks | ✓ Sportsbooks |
| 29 | Which company, according to TechCrunch, has invested $26.3 billion to become the default s | Google | ✓ Google | ✓ Google | ✓ Google |
| 30 | What football club would have been in an improved league position without a ten-point pena | Everton Football Club | ✗ Everton | ✗ Everton | ✗ Everton |
| 31 | What organization, founded in late 2015 and reported on by 'The Age', is also the subject  | OpenAI | ✓ OpenAI | ✓ OpenAI | ✓ OpenAI |
| 32 | What is the name of the AI developed by OpenAI that was reported by both Engadget and Tech | ChatGPT | ✓ ChatGPT | ✓ ChatGPT | ✓ ChatGPT |
| 33 | Which individual, subject to a criminal trial covered by TechCrunch and associated with al | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried[[ ## completed ## ]] | ✓ Sam Bankman-Fried |
| 34 | Who is the individual alleged to have built a successful crypto exchange on falsehoods, co | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 35 | Who is the individual that is accused of using Caroline Ellison as a front for illicit acc | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 36 | Who is the individual whose criminal trial on fraud and conspiracy charges is imminent, as | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 37 | Who is the individual whose criminal trial, involving allegations of directing a $14 billi | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 38 | Who is the individual implicated in court for planning an expert board for FTX without inv | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 39 | Who is the individual facing a jury's assessment of contrasting legal narratives in Fortun | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 40 | Who is the individual under 30, once compared to Warren Buffet and seen as the white horse | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 41 | Who is the individual whose trial involved allegations of fraudulent withdrawals from a tr | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 42 | Which company released a "lite" version of an AI model, is involved in default search engi | Google | ✓ Google | ✓ Google | ✓ Google |
| 43 | Which company, as reported by both TechCrunch and The Verge, has spent billions to maintai | Google | ✓ Google | ✓ Google | ✓ Google |
| 44 | Who is the individual associated with the FTX collapse that was portrayed as a trustworthy | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 45 | What company, covered by both Engadget and Polygon, is responsible for making 300 hardware | Valve | ✓ Valve | ✓ Valve | ✓ Valve |
| 46 | Which company, reported by both The Verge and TechCrunch, has been involved in legal scrut | Google | ✓ Google | ✓ Google | ✓ Google |
| 47 | Which company is at the center of antitrust legal challenges, as reported by TechCrunch an | Google | ✓ Google | ✓ Google | ✓ Google |
| 48 | Who is the individual that, according to articles from Fortune, The Verge, and TechCrunch, | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 49 | What company, which TechCrunch reports spent $26.3 billion in 2021 to ensure its search en | Google | ✓ Google | ✓ Google | ✓ Google |
| 50 | Which company is implicated by allegations of anticompetitive behavior in a class action l | Google | ✓ Google | ✓ Google | ✓ Google |
| 51 | Which company, facing a recent antitrust lawsuit that affected its stock value as reported | Amazon | ✗ Apple | ✓ Amazon | ✓ Amazon |
| 52 | Who became a prominent figure in generative AI technology, notably through ChatGPT, presen | Sam Altman | ✓ Sam Altman | ✓ Sam Altman | ✓ Sam Altman |
| 53 | Which company, currently engaged in a legal dispute covered by both TechCrunch and The Ver | Google | ✗ Epic Games | ✓ Google | ✓ Google |
| 54 | Who is the individual who gained prominence in generative AI technology, has been consider | Sam Altman | ✓ Sam Altman | ✓ Sam Altman | ✓ Sam Altman |
| 55 | Which company, covered by both The Verge and TechCrunch, is involved in making deals with  | Google | ✓ Google | ✓ Google | ✓ Google |
| 56 | Who is the individual associated with using $1 billion of customer funds for a buyout, as  | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 57 | Who is the individual reported by The Verge as having given permission for withdrawals und | Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried | ✓ Sam Bankman-Fried |
| 58 | Which company is at the center of antitrust allegations involving monopolistic behavior in | Google | ✓ Google | ✓ Google | ✓ Google |
| 59 | Which company, portrayed as an antagonist in a trial covered by The Verge and accused by T | Google | ✓ Google | ✓ Google | ✓ Google |
| 60 | Which online betting platform provides a welcome bonus of up to $1000 in bonus bets for ne | Caesars Sportsbook | ✗ FanDuel | ✓ Caesars Sportsbook | ✗ BetMGM Sportsbook |
| 61 | Which team, known for their safe handling throughout a World Cup and previously defeated b | All Blacks | ✗ England | ✗ Insufficient information | ✓ All Blacks |
| 62 | Who is the player that, according to articles from both 'Sporting News' and 'CBSSports.com | Kenneth Walker III | ✗ C.J. Stroud | ✓ Kenneth Walker III | ✓ Kenneth Walker III |
| 63 | Which celebrity, known for experiencing significant events away from media scrutiny, was r | Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift | ✓ Taylor Swift |

### null_query (24 questions)

| # | question | gold | No-tool | Agent | Optimized |
|---|---|---|---|---|---|
| 1 | Considering the information from an article by The Economic Times about Apple India's reve | Insufficient information. | ✗ Bengaluru | ✓ Insufficient information | ✓ Insufficient information |
| 2 | Considering the information from an ESPN article discussing Ross Atkins' strategy for play | Insufficient information. | ✗ C | ✓ Insufficient information | ✓ Insufficient information |
| 3 | Considering the recent developments reported by The Guardian regarding the new transportat | Insufficient information. | ✗ M | ✓ Insufficient information | ✓ Insufficient information |
| 4 | What is the first letter of the name of the Goldman Sachs Group executive who, as reported | Insufficient information. | ✗ D | ✓ Insufficient information | ✓ Insufficient information |
| 5 | Considering the information from an article by The New York Times and another by The Guard | Insufficient information. | ✗ Bucharest | ✓ Insufficient information | ✓ Insufficient information |
| 6 | Considering the performance analysis from an ESPN article and the team strategy insights f | Insufficient information. | ✗ Suryakumar Yadav | ✓ Insufficient information | ✓ Insufficient information |
| 7 | Considering the economic strategies discussed in a Bloomberg article and the environmental | Insufficient information. | ✗ FDP | ✓ Insufficient information | ✓ Insufficient information |
| 8 | Based on a New York Times article discussing Sacha Baron Cohen's advocacy for stricter reg | Insufficient information. | ✗ Borat Sagdiyev | ✗ Borat | ✓ Insufficient information |
| 9 | Considering the economic analysis from The Wall Street Journal and the environmental polic | Insufficient information. | ✗ Saudi Arabia | ✓ Insufficient information | ✓ Insufficient information |
| 10 | What is the first letter of the name of the company that, according to an article from The | Insufficient information. | ✗ S | ✓ Insufficient information | ✗ S |
| 11 | Based on a report from The Wall Street Journal about Apple's financial performance and a s | Insufficient information. | ✗ T | ✓ Insufficient information | ✗ T |
| 12 | Considering the information from a Forbes article detailing the philanthropic efforts of t | Insufficient information. | ✗ Elon Musk | ✗ Elon Musk | ✓ Insufficient information |
| 13 | Considering the information from a New York Times article discussing Barack Obama's enviro | Insufficient information. | ✗ D; 1.5 grade levels | ✓ Insufficient information | ✓ Insufficient information |
| 14 | Based on the information from a New York Times article detailing the latest advancements i | Insufficient information. | ✗ OpenAI | ✓ Insufficient information | ✓ Insufficient information |
| 15 | Considering the information from an article by Variety and another by The Hollywood Report | Insufficient information. | ✗ April O'Neil | ✓ Insufficient information | ✓ Insufficient information |
| 16 | Considering the volatility of cryptocurrency markets as reported by Coinmarketcap in their | Insufficient information. | ✗ B | ✓ Insufficient information | ✓ Insufficient information |
| 17 | Considering the labor issues reported by The New York Times and the investment plans discu | Insufficient information. | ✗ Samsung | ✓ Insufficient information | ✓ Insufficient information |
| 18 | Considering the information from an article in The New York Times and another in Architect | Insufficient information. | ✗ New York City | ✓ Insufficient information | ✓ Insufficient information |
| 19 | Considering the information from a BBC article detailing the expansion of M-Pesa's service | Insufficient information. | ✗ K | ✗ K | ✗ K |
| 20 | Considering the economic developments reported by Bloomberg and the agricultural advanceme | Insufficient information. | ✗ A | ✓ Insufficient information | ✓ Insufficient information |
| 21 | Which character in "Only Murders in the Building," as reported by The New York Times, is a | Insufficient information. | ✗ Mabel Mora | ✓ Insufficient information | ✓ Insufficient information |
| 22 | What is the first letter of the name of the CEO who, according to a Bloomberg article, ann | Insufficient information. | ✗ E | ✗ E | ✗ E |
| 23 | Considering the information from a New York Times article detailing Mattel Creations' coll | Insufficient information. | ✗ Freddy Krueger | ✓ Insufficient information | ✓ Insufficient information |
| 24 | Considering the information from a New York Times article detailing Salehe Bembury's colla | Insufficient information. | ✗ C | ✓ Insufficient information | ✓ Insufficient information |

### temporal_query (46 questions)

| # | question | gold | No-tool | Agent | Optimized |
|---|---|---|---|---|---|
| 1 | Was there a discrepancy in the portrayal of Israel's security situation after the report b | no | ✗ Yes | ✗ Yes | ✗ Yes |
| 2 | Between the TechCrunch report on Google's AI demo involving the Gemini Ultra model and the | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 3 | Is the promotional offer for new users of sportsbooks reported by Sporting News consistent | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 4 | Between the report from The Age on Google's perceived fairness in search results published | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 5 | Between the TechCrunch report on Sam Bankman-Fried prior to the start of his trial and the | Yes | ✗ No | ✗ Insufficient information | ✓ Yes |
| 6 | Did Engadget report a discount on the 13.6-inch MacBook Air before The Verge reported a di | Yes | ✓ Yes | ✗ Insufficient information | ✗ No |
| 7 | Has the focus on the impact of sleep on the immune system remained consistent in the repor | Yes | ✓ Yes | ✗ No | ✓ Yes |
| 8 | Between the article from Polygon published on September 26, 2023, highlighting individuals | Consistent | ✓ consistent | ✗ Insufficient information | ✗ Insufficient information |
| 9 | Between the report by The Verge on Apple's defense of its Google Search deal published on  | no | ✓ No | ✓ No | ✗ Yes |
| 10 | After Sporting News reported on NBA MVP odds with Jokic and Giannis as early favorites on  | Consistent | ✓ consistent | ✗ Insufficient information | ✗ Insufficient information |
| 11 | Was there no change in the portrayal of Sam Bankman-Fried's actions from the perspective o | no | ✓ No | ✓ No | ✓ No |
| 12 | Was the reporting on Valve's improvements to the Steam Deck hardware inconsistent after th | no | ✓ No | ✗ Insufficient information | ✓ No |
| 13 | After TechCrunch reported on Meta's moderation issues affecting Palestinian voices on Octo | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 14 | Between the report by Fortune on October 4, 2023, stating that Sam Bankman-Fried persuaded | Consistent | ✗ Inconsistent | ✗ Inconsistent | ✗ Inconsistent |
| 15 | Between the TechCrunch article on Google's Gemini and its performance claims, and the Tech | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 16 | Between the Sporting News report on the Minnesota Vikings' offensive performance published | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 17 | Did The Age report on November 7, 2023, contradict the allegations of Donald Trump's finan | no | ✓ No | ✗ Insufficient information | ✓ No |
| 18 | Has the portrayal of Google's market practices in reports by The Age before October 22, 20 | no | ✗ Yes | ✗ Insufficient information | ✗ Yes |
| 19 | Did the report by Fortune on October 4, 2023, regarding Sam Bankman-Fried's alleged use of | no | ✗ Yes | ✗ Insufficient information | ✓ No |
| 20 | Between the report from The Verge on the Epic v. Google case and the subsequent report fro | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 21 | Has the reporting on player actions in sports by Sporting News remained consistent between | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 22 | After the report by Cnbc \| World Business News Leader on October 6, 2023, stating that bu | Consistency | ✓ Consistency | ✗ Insufficient information | ✓ Consistency |
| 23 | Between the TechCrunch report on EU's call for AI safeguards related to deepfake election  | No | ✗ Yes | ✗ Yes | ✓ No |
| 24 | Between the TechCrunch report on Sam Bankman-Fried's trial published on October 6, 2023, a | no | ✓ No | ✓ No | ✓ No |
| 25 | After the Polygon report on the Steam Deck OLED improvements published on November 9, 2023 | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 26 | Between the article from 'The Verge' published on October 4, 2023, emphasizing the thoroug | Consistent | ✓ consistent | ✓ consistent | ✓ Consistent |
| 27 | Did the performance of "Nike's Latin America and Asia Pacific unit" as reported by 'Cnbc \ | Agreement | ✓ Agreement | ✓ Agreement | ✗ Insufficient information |
| 28 | Was there inconsistency in the TechCrunch report on Epic Games' antitrust battle with Goog | no | ✓ No | ✓ No | ✓ No |
| 29 | Between the report from The Verge on November 5, 2023, regarding the Epic v. Google case a | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 30 | After TechCrunch reported on Biden's AI Executive Order as broad but lacking depth without | Consistent | ✓ consistent | ✓ consistent | ✓ Consistent |
| 31 | After The Age reported on Travis Kelce's Super Bowl victories on September 26, 2023, did Y | Yes | ✓ Yes | ✗ Insufficient information | ✓ Yes |
| 32 | After the Sporting News report on Tyreek Hill's chances of achieving 2,000-plus receiving  | No | ✗ Yes | ✗ Yes | ✓ No |
| 33 | Was the policy on price matching for customers at HP inconsistent according to The Verge b | no | ✗ Yes | ✗ Insufficient information | ✗ Insufficient information |
| 34 | Is the reporting on "Jada Pinkett Smith and Will Smith's marriage" by 'The Independent - L | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 35 | Was the narrative regarding Sam Bankman-Fried's management of his business ventures consis | no | ✓ No | ✓ No | ✓ No |
| 36 | Did The Verge's report on October 12, 2023, regarding Caroline Ellison's confession contra | no | ✗ Yes | ✓ No | ✗ Yes |
| 37 | Was there inconsistency in the portrayal of Sam Bankman-Fried's actions related to the FTX | no | ✓ No | ✗ Insufficient information | ✓ No |
| 38 | After Jerome Powell's aggressive interest rate hikes mentioned by 'Fortune' on October 6th | Consistent | ✓ consistent | ✓ consistent | ✗ Insufficient information |
| 39 | Between the report by Fortune on Sam Bankman-Fried's influence on a colleague to join his  | Yes | ✓ Yes | ✗ Insufficient information | ✗ Insufficient information |
| 40 | Between the report from The Independent - Life and Style on Travis Kelce's absence at a Ta | no | ✗ Yes | ✗ Yes | ✗ Yes |
| 41 | Has the portrayal of the 'vampire cause' in Polygon articles changed between the November  | no | ✗ Yes | ✗ Insufficient information | ✗ Yes |
| 42 | Between the TechCrunch report on Uber's measures to prevent sexual assaults published on O | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 43 | After The Independent - Life and Style reported on Britney Spears' forced lithium intake o | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 44 | Between the Engadget report on the Steam Deck OLED published on November 9, 2023, at 18:00 | Yes | ✓ Yes | ✓ Yes | ✓ Yes |
| 45 | Between the TechCrunch report on Sam Bankman-Fried's trial published on October 1, 2023, a | no | ✓ No | ✗ Insufficient information | ✓ No |
| 46 | Has the portrayal of Sam Bankman-Fried's legal situation in TechCrunch articles changed be | no | ✗ Yes | ✗ Insufficient information | ✓ No |
