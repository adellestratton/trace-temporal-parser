# Gold-target guide for the stress set

A reference for filling in the **gold fields** of each stress question in `src/parser/build_stress_set.py`. Fill these five fields for every question:

| Field | What to write | Example |
|---|---|---|
| `'type'` | One of the three query types below | `'fact_at_date'` |
| `'subject'` | The subject, copied **exactly** from the question, brackets included. Leave out an extra "the" before it | `'Government (France)'` |
| `'relation'` | One label from the table below, copied exactly with underscores and capitals | `'Impose_state_of_emergency_or_martial_law'` |
| `'date'` | The date in the question, always as YYYY-MM-DD with zeros | `'2005-11-08'` |
| `'gold_by'` | Your initials (I did this for you already) | `'MK'` | 

Fill in your answer **before** asking what they mean.

## 1. Query type

| Type | The question asks… | Signal words |
|---|---|---|
| `'fact_at_date'` | what happened **on** the date | "on", "that day", a date with no before/after |
| `'next_after'` | the **next** event, strictly **after** the date | "after", "next", "following", "subsequently" |
| `'previous_before'` | the **last** event, strictly **before** the date | "before", "prior to", "previously", "last", "most recently" |

## 2. Relation: the shortcut

Every stress question uses a **test chain** (the script refuses anything else), so the relation must be one of the relations listed for that subject. **Look the subject up in the right-hand column below, or in `stress_set_wordbank.md`.** If the subject has only one relation, that is the answer. If it has several (Japan, France, Cambodia, Police (Malaysia), …), choose by the verb in the question.

Only **34 of the 47 relations** occur in test chains. They are all below, grouped by theme. The other 13 are listed at the end for completeness; they can never be the right answer here.

## 3. The 34 relations you can choose from

### Talking and statements

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Make_statement` | Makes a public statement or comment (neutral; not praise, criticism or optimism). Answer: who the statement was directed at. | Ali Tayyebnia, City Mayor (China), Gholamali Haddad Adel, Health Ministry (Malaysia), Independent Electoral Commission (South Africa), Islamic Preacher (Iran), Mangosuthu Buthelezi, Mbhazima Samuel Shilowa, Mehdi Karrubi, Michael Noonan, Mohammad Ali Jafari, Mohammad Nahavandian, Morteza Sarmadi, Nuri al-Maliki, Oluṣẹgun Ọbasanjọ, Patrick Manning, Sabah Khaled Al-Hamad Al-Sabah, UN Mission in Sudan, Wang Yi |
| `Make_optimistic_comment` | Says something positive or hopeful about someone or something. Answer: who the comment was about or to. | Eshaq Jahangiri, Ma Ying Jeou, Yasuo Fukuda |
| `Consult` | Holds talks, meets or consults with someone (general meetings, not formal negotiation). Answer: who they met or consulted. | Military Personnel (Thailand), Yoshihiko Noda |
| `Make_an_appeal_or_request` | Asks or requests something from someone (polite, weaker than a demand). Answer: who was asked. | Alexis Tsipras |
| `Demand` | Demands something from someone (stronger than a request). Answer: who the demand was made to. | France, Kaoru Yosano |
| `Threaten` | Threatens someone. Answer: who was threatened. | UN Security Council |

### Blame and disapproval

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Criticize_or_denounce` | Criticises, condemns or denounces someone (disapproval, not an accusation of a specific wrong). Answer: who was criticised. | Benjamin Netanyahu, Cambodia, Citizen (Sudan), Envoy (United States), Naval (United States), Opposition Supporter (Pakistan), Roh Moo Hyun, Shirin Ebadi, South Korea, Vietnam |
| `Accuse` | Blames or accuses someone of wrongdoing in general (not specifically human rights). Answer: who was accused. | Association of Southeast Asian Nations, Citizen (Sudan), France, Military (South Sudan), Shirin Ebadi |
| `Accuse_of_human_rights_abuses` | Accuses someone specifically of human rights abuses or violations. Answer: who was accused. | Human Rights Watch |
| `Reject_plan,_agreement_to_settle_dispute` | Rejects a peace plan or an agreement to settle a dispute. Answer: the other side. | Cambodia |

### Cooperation that actually happened

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Engage_in_diplomatic_cooperation` | Actually cooperates diplomatically: joint diplomatic work, support, working together. Answer: the partner. | Angola, Association of Southeast Asian Nations, Kazakhstan, Laos, Lee Myung Bak, Malaysia |
| `Cooperate_economically` | Actually cooperates on economic matters: trade, investment, business deals. Answer: the economic partner. | Business (Germany), Business (Taiwan), South Africa |
| `Make_a_visit` | Travels to and visits a place or person. Answer: where or whom they visited. | Adil Abdul-Mahdi, Association of Southeast Asian Nations, Chen Deming, Envoy (United States), Japan Self-Defense Forces, Mahmoud Abbas, Sondhi Limthongkul, Thailand |
| `Provide_military_aid` | Gives military aid, equipment or training. Answer: who received it. | Military (New Zealand) |
| `Grant_asylum` | Gives asylum or refuge to people. Answer: where the people came from (the label reads "to individuals from"). | South Korea |
| `Declare_truce,_ceasefire` | Declares a truce or ceasefire. Answer: the other side of the truce. | Japan |

### Saying they INTEND to do something

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Express_intent_to_cooperate` | SAYS it intends or wants to cooperate (a promise or pledge, general kind). Answer: the intended partner. | Japan |
| `Express_intent_to_engage_in_diplomatic_cooperation_(such_as_policy_support)` | SAYS it intends to cooperate diplomatically or support someone's policy (a promise, not the act). Answer: the intended partner. | Cambodia |
| `Express_intent_to_meet_or_negotiate` | SAYS it wants or plans to meet or hold talks (a stated wish, not the meeting itself). Answer: who they want to meet. | Citizen (Tanzania), Government (Qatar), Jack Straw, Japan, Men (France), Representatives (France) |
| `Express_intent_to_de-escalate_military_engagement` | Says it intends to reduce military tension or fighting. Answer: the other side. | Ma Ying Jeou |

### Pressure and cutting ties

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Impose_embargo,_boycott,_or_sanctions` | Puts sanctions, an embargo or a boycott on someone. Answer: who was sanctioned. | Japan |
| `Reduce_or_break_diplomatic_relations` | Cuts back or breaks off diplomatic ties. Answer: the other country or party. | Abhisit Vejjajiva, Japan |
| `Impose_state_of_emergency_or_martial_law` | Declares a state of emergency or martial law. Answer: the place or people affected. | Government (France) |
| `Arrest,_detain,_or_charge_with_legal_action` | Arrests, detains, charges, indicts or takes legal action against someone. Answer: who was arrested or charged. | Other Authorities / Officials (Mexico), Special Court (Sierra Leone), Special Court for Sierra Leone |
| `Confiscate_property` | Seizes or confiscates property or goods. Answer: whose property was taken. | Police (Malaysia) |

### Force, shows of force and protest

| Relation label (copy exactly) | Meaning | Test subjects with this relation |
|---|---|---|
| `Use_conventional_military_force` | Attacks with regular military force (troops, air strikes, shelling, armed clashes). Answer: who was attacked. | Ethiopia, France, Government (Nigeria), Iraq, Ogaden National Liberation Front, Police (Malaysia), Police (Mauritania), South Sudan, Sudan People's Liberation Army |
| `Use_unconventional_violence` | Violence outside regular warfare: assaults, abductions, killings, attacks by gangs, criminals or police. Answer: the victim. | Armed Gang (Thailand), Criminal (China), Militant (Boko Haram), Police (Malaysia), Thief (Thailand) |
| `Conduct_suicide,_car,_or_other_non-military_bombing` | Carries out a bombing (suicide, car or other non-military bomb). Answer: who or where was bombed. | Armed Gang (Thailand) |
| `Occupy_territory` | Takes over or occupies land. Answer: whose territory it was. | Citizen (Thailand), South Sudan |
| `Retreat_or_surrender_militarily` | Retreats from or surrenders to someone militarily. Answer: who they retreated from or surrendered to. | Armed Rebel (Yemen), Sudan People's Liberation Army |
| `Mobilize_or_increase_armed_forces` | Mobilises troops or increases armed forces. Answer: who it was directed at. | Military (South Sudan) |
| `Mobilize_or_increase_police_power` | Deploys or increases police forces. Answer: who it was directed at. | Police (Malaysia), Police (South Korea) |
| `Demonstrate_military_or_police_power` | Shows off military or police strength (parades, exercises, shows of force) without attacking. Answer: who it was aimed at. | Government (France) |
| `Demonstrate_or_rally` | Holds a protest, demonstration or rally. Answer: who or what the protest was directed at. | Citizen (Mauritania) |

## 4. Easily confused pairs

| If torn between… | Choose by… |
|---|---|
| `Criticize_or_denounce` vs `Accuse` | Criticise = disapproves or condemns. Accuse = blames them for a specific wrongdoing. |
| `Accuse` vs `Accuse_of_human_rights_abuses` | Use the human-rights one only when the question mentions human rights, abuses or atrocities. (Only Human Rights Watch has it in test.) |
| `Engage_in_diplomatic_cooperation` vs `Express_intent_to_engage_in_diplomatic_cooperation_(such_as_policy_support)` | Did it **happen** (worked with, cooperated) or did they **say they would** (pledged, promised, offered)? |
| `Consult` vs `Express_intent_to_meet_or_negotiate` | Consult = they actually met or talked. Intent = they said they **want** to meet or talk. |
| `Make_an_appeal_or_request` vs `Demand` | Asked or requested (polite) vs demanded or insisted (forceful). |
| `Make_statement` vs `Make_optimistic_comment` | Optimistic only when the question says positive, hopeful, upbeat, confident. |
| `Use_conventional_military_force` vs `Use_unconventional_violence` | Regular military attack, troops, strikes, clashes vs assault, abduction, killing or attacks by gangs, criminals or police. The subject usually settles it: check which one it has. Police (Malaysia) and Armed Gang (Thailand) have both, so read the verb. |
| `Use_unconventional_violence` vs `Conduct_suicide,_car,_or_other_non-military_bombing` | Bombing questions go to the bombing label. |
| `Demonstrate_military_or_police_power` vs `Mobilize_or_increase_armed_forces` / `..._police_power` | A show of force (parades, drills, displays) vs actually deploying or increasing forces. |
| `Demonstrate_military_or_police_power` vs `Demonstrate_or_rally` | Show of force by armed forces or police vs a public protest or rally. |
| `Mobilize_or_increase_armed_forces` vs `Mobilize_or_increase_police_power` | Military vs police. |

## 5. Not usable in the stress set (no test chain) -- Don't worry about these.

| Relation label | Meaning |
|---|---|
| `Appeal_for_diplomatic_cooperation_(such_as_policy_support)` | Asks someone for diplomatic support or cooperation. |
| `Discuss_by_telephone` | Speaks with someone by phone. |
| `Engage_in_negotiation` | Negotiates formally with someone. |
| `Express_intent_to_cooperate_economically` | Says it intends to cooperate economically. |
| `Express_intent_to_settle_dispute` | Says it intends to settle a dispute. |
| `Increase_military_alert_status` | Raises military alert levels. |
| `Increase_police_alert_status` | Raises police alert levels. |
| `Investigate` | Investigates someone. |
| `Praise_or_endorse` | Praises or endorses someone. |
| `Reduce_relations` | Reduces relations in general (not specifically diplomatic). |
| `Sign_formal_agreement` | Signs a formal agreement or treaty. |
| `fight_with_artillery_and_tanks` | Fights using artillery and tanks. |
| `fight_with_small_arms_and_light_weapons` | Fights using guns and light weapons. |
