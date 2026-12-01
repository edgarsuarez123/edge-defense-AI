# Golden quote review sheet

Each answerable query lists the quote(s) that mark the chunk holding the answer. A chunk counts as a hit only if it contains the quote.
**Check each one:** (1) does the quote actually answer (part of) the query? (2) is the grade right (2 = direct answer, 1 = supporting)? Mark any that are wrong. The quote text is verified verbatim against the PDF page by `evals/metrics/validate_golden_quotes.py`, so this review is about *relevance*, not typos.

## `x-01` (multihop) — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?

- **grade 2** · atp3-01-81.pdf p48 · _Handheld jammer example_  
  > It is a handheld, battery-operated, dismounted, electronic attack device specifically designed to defeat group 1 and 2 UASs.
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p8 · _Transmission range_  
  > It can transmit image data at distances of up to 9.32 mi (15 km)
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p104 · _Specifications_  
  > Max Transmission Distance (Unobstructed, free of interference) NCC / FCC: 15 km CE / MIC: 8 km SRRC: 8 km

## `x-02` (multihop) — A contractor says they will fly a Matrice 300 RTK over our base after sundown. What does the FAA expect for night flights, and what lights does the aircraft itself have?

- **grade 2** · AC_107-2A.pdf p22 · _5.7 Civil twilight and night operations_  
  > A certificated remote pilot receives night operations privileges and may operate at night only after completing either a knowledge test
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p17 · _Aircraft beacons_  
  > Aircraft Beacons Enables aircraft identification during flight at night or in low light areas.

## `x-03` (multihop) — How can we tell a compliant civilian drone that is broadcasting an ID from a hostile one, and what are the permission levels for engaging an unknown drone?

- **grade 2** · AC_107-2A.pdf p32-33 · _5.17 Remote identification_  
  > Standard remote identification unmanned aircraft broadcast certain message elements over radio frequency (RF) spectrum.
- **grade 2** · atp3-01-81.pdf p17 · _Weapons control status_  
  > The three weapon control statuses for C-UASs are— Weapons free.

## `x-04` (multihop) — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?

- **grade 2** · atp3-01-81.pdf p35 · _Nonphysical defeat methods_  
  > Examples of nonphysical methods include, but are not limited to— Radio frequency jamming.
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p24 · _Failsafe RTH_  
  > Failsafe RTH (enabled in the app) is automatically activated if the remote controller and the aircraft are disconnected.
- **grade 1** · M300_RTK_User_Manual_EN_v4.0.pdf p101 · _Failsafe indicator_  
  > When the Aircraft Status Indicators blink yellow rapidly during flight, the aircraft has entered Failsafe mode.

## `ac-01` (paraphrase) — My drone clipped a parked car and the repair came to about $800. Do I have to tell the FAA, and by when?

- **grade 2** · AC_107-2A.pdf p16-17 · _4.4-4.4.1_  
  > The accident report must be made within 10 calendar-days of the operation that created the injury or damage.

## `ac-02` (factoid) — How high am I allowed to fly my drone when I'm working right next to a tall building?

- **grade 2** · AC_107-2A.pdf p29 · _5.12_  
  > Cannot be flown higher than 400 feet above ground level (AGL), unless flown within a 400-foot radius of a structure

## `ac-03` (paraphrase) — Can I just use binoculars or my FPV goggles to keep track of the drone instead of looking at it?

- **grade 2** · AC_107-2A.pdf p24 · _5.9.1_  
  > First person view devices may be used during operations, but do not satisfy the VLOS requirement.

## `ac-04` (paraphrase) — Do I need to call anybody before flying near a small airfield that has no control tower?

- **grade 2** · AC_107-2A.pdf p25-26 · _5.10.1_  
  > Unless the flight is conducted within controlled airspace, no notification or authorization is necessary to operate a small unmanned aircraft

## `ac-05` (paraphrase) — How often do I have to redo training to keep my remote pilot certificate valid?

- **grade 2** · AC_107-2A.pdf p39 · _6.7.2_  
  > the certificate holder must successfully complete recurrent training within 24 calendar-months of passing either an initial knowledge test
- **grade 1** · AC_107-2A.pdf p40 · _Fig 6-1_  
  > The next recurrent knowledge training must be completed no later than October 31, 2022, which does not exceed 24 calendar-months.

## `ac-06` (paraphrase) — Can a coworker who isn't certified fly my drone while I stand next to them?

- **grade 2** · AC_107-2A.pdf p19-20 · _5.2.2_  
  > may operate the small UAS under part 107, as long as he or she is directly supervised

## `ac-07` (paraphrase) — If something goes badly wrong mid-flight, am I allowed to break the flight rules to deal with it, and do I owe the FAA anything afterward?

- **grade 2** · AC_107-2A.pdf p33 · _5.18_  
  > the remote PIC is permitted to deviate from any rule of part 107 to the extent necessary

## `ac-08` (acronym) — What's the max number of seconds VLOS can be broken before it's a violation?

- **grade 2** · AC_107-2A.pdf p23-24 · _5.9_  
  > no specific time interval exists in which interruption of VLOS is permissible

## `ac-09` (acronym) — Which Part 107 rules can I actually get a CoW for?

- **grade 2** · AC_107-2A.pdf p33-34 · _5.20_  
  > A list of the sections of part 107 subject to waiver are listed below

## `ac-10` (acronym) — What's a FRIA and when would a pilot with a non-Remote-ID drone use one?

- **grade 2** · AC_107-2A.pdf p32-33 · _5.17.3_  
  > or the small unmanned aircraft may be operated within an FAA-recognized identification area (FRIA)

## `ac-11` (multihop) — I built my own drone from parts and want to fly it at night over a crowded stadium event. What stands in my way?

- **grade 2** · AC_107-2A.pdf p22 · _5.7.2_  
  > must have completed either an initial knowledge test or recurrent training that have been updated to include night operations
- **grade 2** · AC_107-2A.pdf p23 · _5.8_  
  > operating a small unmanned aircraft as a Category 1, 2, or 4 operation in sustained flight over open-air assemblies
- **grade 2** · AC_107-2A.pdf p54 · _8.4.2_  
  > Someone who builds a small unmanned aircraft from separate components and parts not from a kit is an applicant.

## `ac-12` (multihop) — I'm launching right at dusk. What do I need on the aircraft and what do I need on me?

- **grade 2** · AC_107-2A.pdf p22 · _5.7.1_  
  > the small unmanned aircraft must be equipped with anti-collision lighting visible for at least 3 statute miles (sm)
- **grade 2** · AC_107-2A.pdf p28 · _5.11.1_  
  > Ensure the small unmanned aircraft anti-collision light(s) function(s) properly prior to any flight that will occur during civil twilight

## `ac-13` (multihop) — My 2 lb quadcopter can hit the ground at 28 ft/s. Is that low enough energy to fly over people, and in which category?

- **grade 2** · AC_107-2A.pdf p59 · _8.6.1.5_  
  > KEimpact = 0.0155 × w × v2 Where KEimpact is the maximum impact kinetic energy in ft-lbs
- **grade 2** · AC_107-2A.pdf p60 · _Table 8-5_  
  > Weight (lbs) Category 2 (11 ft-lbs) Category 3 (25 ft-lbs) 1.0 26 40 1.5 22 33 2.0 19 28

## `ac-14` (multihop) — Can a Category 2 drone be flown over people after dark, and what do I need to do about lighting?

- **grade 2** · AC_107-2A.pdf p80 · _8.14_  
  > The categories and their respective restrictions for operations over people do not change due to conditions of night.
- **grade 2** · AC_107-2A.pdf p22 · _5.7.2_  
  > Second, the small unmanned aircraft must have lighted anti-collision lighting that is visible for at least 3 sm.

## `atp-01` (factoid) — How far does the handheld drone jammer in the example equipment list reach, and does the operator have to keep the drone in sight?

- **grade 2** · atp3-01-81.pdf p48 · _B-3/B-4 Drone Buster_  
  > operate strictly by line of sight, and it requires the operator to maintain eyes on the target

## `atp-02` (paraphrase) — When the warning goes out about an incoming drone, what is the first thing a soldier should do?

- **grade 2** · atp3-01-81.pdf p32 · _3-65 Bottom-up Approach_  
  > upon receiving the air threat warning, their first reaction is to freeze

## `atp-03` (paraphrase) — How far above and below the horizon should a lookout search for drones, and how can I eyeball that angle?

- **grade 2** · atp3-01-81.pdf p28 · _3-57 Air Guards_  
  > The correct limit of search is 20 degrees above and below the horizon.
- **grade 1** · atp3-01-81.pdf p29 · _3-58 vertical scan_  
  > the air guard should scan using the same pattern to approximately 20 degrees above and below the horizon

## `atp-04` (paraphrase) — A small tactical drone is crossing in front of my squad; how far ahead of it should we aim?

- **grade 2** · atp3-01-81.pdf p34 · _3-77 Aiming Points, Table 3-2_  
  > Group 1 UAS Crossing 0.5 football fields in front Group 2 UAS Crossing 1 football field in front
- **grade 1** · atp3-01-81.pdf p10 · _Table 1-1 UAS Groups_  
  > See table 1-1 for a brief description of the UAS Groups.

## `atp-05` (paraphrase) — We found a crashed enemy quadcopter; what do we do before touching it?

- **grade 2** · atp3-01-81.pdf p36-37 · _3-87/3-88 Exploit_  
  > they will use their optics from a safe distance to look for indicators or presence of suspicious items

## `atp-06` (paraphrase) — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?

- **grade 2** · atp3-01-81.pdf p17 · _2-10 Weapons Control Status_  
  > The three weapon control statuses for C-UASs are— Weapons free.

## `atp-07` (factoid) — Why do base radars have such a hard time picking up cheap hobby-grade quadcopters?

- **grade 2** · atp3-01-81.pdf p11 · _Note after Table 1-1 (sUAS)_  
  > The low radar cross-section is harder to detect by friendly forces' early warning and detection capabilities.
- **grade 1** · atp3-01-81.pdf p13 · _1-9 Additional Considerations_  
  > face challenges detecting the UAS Groups 1, 2, and 3 at sufficient ranges

## `atp-08` (acronym) — ADW red, yellow, white: what does each one mean?

- **grade 2** · atp3-01-81.pdf p16 · _2-8/2-9 Air Defense Warning Conditions_  
  > red, yellow, and white, with red being the most urgent.

## `atp-09` (acronym) — What's a PPL, and who puts one together at brigade?

- **grade 2** · atp3-01-81.pdf p17 · _2-12/2-13 Prioritized Protection List_  
  > The brigade’s protection cell uses criticality, threat vulnerability, and threat probability to prioritize identified critical assets.

## `atp-10` (acronym) — How much gap do I need between a ULCANS net and the vehicle underneath for it to work?

- **grade 2** · atp3-01-81.pdf p23 · _3-18 ULCANS_  
  > ULCANS are only effective if there is at least 2 feet of space between the ULCANS and the camouflaged equipment

## `atp-11` (multihop) — What can a defender exploit to figure out where the person flying a drone is standing?

- **grade 2** · atp3-01-81.pdf p12 · _1-5/1-6 Command and control uplink_  
  > The command and control uplink signal can be used to geo-locate the actual operator of the UAS.
- **grade 2** · atp3-01-81.pdf p13 · _1-10 Threat UAS limitations_  
  > Some commercial UAS emit electronic data that if collected can reveal its operator’s location.

## `atp-12` (multihop) — What should the intelligence shop collect about enemy drones when helping a battalion plan protection, and what questions does the threat template answer?

- **grade 2** · atp3-01-81.pdf p19 · _2-21 Battalion threat assessment_  
  > A threat assessment includes, but is not limited to— Possible threat UAS groups operating in battalion area of operations.
- **grade 2** · atp3-01-81.pdf p39-40 · _4-6 Evaluate the threat (UAS template)_  
  > The creation of an unmanned aircraft system template is done and works to answer the following information requirements

## `atp-13` (multihop) — Who decides whether the unit shoots rifles at a drone, and at about what distance is it pointless?

- **grade 2** · atp3-01-81.pdf p33 · _3-73 Small Arms Defense Techniques_  
  > The decision to fire small arms against threat UASs is the unit commander's and is based on the situation.
- **grade 2** · atp3-01-81.pdf p34 · _3-75 Volume Fire_  
  > Using small arms at this range is ineffective while the best possibility may be the use of the main gun

## `atp-14` (multihop) — Which parts of an enemy drone system are the most valuable to hit on the ground, and what help can other services give against the biggest drones?

- **grade 2** · atp3-01-81.pdf p41 · _4-12 to 4-15 Targeting considerations_  
  > Most UAV are dependent on a connection with ground control stations for command and control data links.
- **grade 2** · atp3-01-81.pdf p42 · _4-16/4-17 Joint Considerations_  
  > Air Force, Navy, and Marine Corps aviation assets can assist especially against the larger UAS groups by conducting air interdiction.

## `m300-01` (paraphrase) — How long can the Matrice 300 RTK stay airborne with no payload before the batteries run out?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p7-8 · _Introduction / Feature Highlights_  
  > Without a payload, the M300 RTK has a flight time of up to 55 minutes.
- **grade 1** · M300_RTK_User_Manual_EN_v4.0.pdf p103 · _Specifications - Aircraft_  
  > Max Forward Flight Time (Sea level) 45 minutes (Load weight 700 g)

## `m300-02` (factoid) — What wind speed is too strong to fly the Matrice 300 RTK safely?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p93 · _Flight Environment Requirements_  
  > DO NOT use the aircraft in severe weather conditions such as where wind speeds exceed 12 m/s.
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p103 · _Specifications - Aircraft_  
  > Max Wind Resistance 12 m/s Max Forward Flight Time (Sea level) 45 minutes (Load weight 700 g)

## `m300-03` (paraphrase) — Can the Matrice 300 RTK fly in the rain, and under what conditions does its water protection stop applying?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p39 · _IP45 Protection Rating_  
  > the M300 RTK achieves an IP45 protection rating by IEC60529 standards when equipped with TB60 Intelligent Flight Batteries

## `m300-04` (factoid) — What ambient temperatures can the Matrice 300 RTK safely operate in?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p3 · _Using This Manual - operating temperature note_  
  > The operating temperature of this product is -20° to 50° C.
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p104 · _Specifications - Operating Temperature_  
  > Ingress Protection Rating IP45 GNSS GPS+GLONASS+BeiDou+Galileo Operating Temperature -20° to 50°C (-4° to 122° F)

## `m300-05` (factoid) — How far away can the operator still receive a live video feed from the Matrice 300 RTK?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p8 · _Feature Highlights - Smart Controller transmission_  
  > It can transmit image data at distances of up to 9.32 mi (15 km)
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p104 · _Specifications - Smart Controller_  
  > Max Transmission Distance (Unobstructed, free of interference) NCC / FCC: 15 km CE / MIC: 8 km SRRC: 8 km

## `m300-06` (paraphrase) — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p103 · _Specifications - Aircraft_  
  > Max Payload 2700 g Max Takeoff Weight 9000 g

## `m300-07` (acronym) — AirSense ADS-B reception radius and which standards it listens to

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p38 · _DJI AirSense_  
  > receiving flight information broadcast from ADS-B transceivers that comply with 1090ES or UAT standards within a radius range of 10 kilometers
- **grade 1** · M300_RTK_User_Manual_EN_v4.0.pdf p7 · _Introduction_  
  > The built-in AirSense system alerts you of nearby aircraft in the surrounding airspace to ensure safety.

## `m300-08` (acronym) — D-RTK 2 mobile station range FCC vs CE

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p37 · _D-RTK - Using the DJI D-RTK 2 Mobile Station_  
  > Mobile Station range: 12 km (NCC / FCC), 6 km (SRRC / CE / MIC)

## `m300-09` (multihop) — What happens if the Matrice 300 RTK loses the controller link in flight, and how can we tell from its lights?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p16 · _Flight Status Indicator - signal lost pattern_  
  > Fast yellow flashing Remote Controller Signal Lost Slow red flashing Low Battery Warning
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p24 · _Failsafe RTH_  
  > Failsafe RTH (enabled in the app) is automatically activated if the remote controller and the aircraft are disconnected.
- **grade 1** · M300_RTK_User_Manual_EN_v4.0.pdf p101 · _Flight Test - failsafe indicator note_  
  > When the Aircraft Status Indicators blink yellow rapidly during flight, the aircraft has entered Failsafe mode.

## `m300-10` (multihop) — We are running Matrice 300 RTK missions at a site that drops to minus 15 C at night. What should we do about the batteries, and is that temperature even within what the aircraft is rated for?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p35 · _Heating the Battery_  
  > the battery will automatically heat up to maintain a temperature between 61° F (16° C) and 68° F (20° C)
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p36 · _Low Temperature Notice_  
  > To ensure optimal performance of the battery, keep the battery temperature above 16° C.
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p104 · _Specifications - Operating Temperature_  
  > Ingress Protection Rating IP45 GNSS GPS+GLONASS+BeiDou+Galileo Operating Temperature -20° to 50°C (-4° to 122° F)

## `m300-11` (multihop) — With the stock batteries installed, roughly how much payload can we add to the Matrice 300 RTK and still operate at 5,000 m above sea level?

- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p103 · _Specifications - weight and service ceiling_  
  > Max Service Ceiling Above Sea Level 5000 m (with 2110 Propellers, and takeoff weight ≤7 kg)
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p105 · _Specifications - Intelligent Flight Battery weight_  
  > Net Weight (Single One) Approx. 1.35 kg
- **grade 2** · M300_RTK_User_Manual_EN_v4.0.pdf p27 · _Propellers Usage Guide_  
  > Propellers Usage Guide M300 RTK uses the 2110 propeller
