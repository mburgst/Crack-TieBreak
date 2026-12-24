// Playing guide of the onefile, newly written, not a copy of the manual.
// At most 38 columns and 18 lines per page; the reader uses rows 0-1 and 22-24.

.macro Line(text) {
    .text text
    .byte 13
}
.macro Title(text) {
    Line(text)
    .byte 13
}

docs_page_lo:
    .byte <docs_page_0, <docs_page_1, <docs_page_2, <docs_page_3, <docs_page_4, <docs_page_5, <docs_page_6, <docs_page_7
docs_page_hi:
    .byte >docs_page_0, >docs_page_1, >docs_page_2, >docs_page_3, >docs_page_4, >docs_page_5, >docs_page_6, >docs_page_7

docs_page_0:
    Title("1. STARTING THIS EDITION")
    Line("THE START MENU: P PLAYS, D OPENS THIS")
    Line("GUIDE. THE GAME STARTS WITHOUT ANY")
    Line("RELOADING, ALSO AFTER THE GUIDE.")
    Line("")
    Line("STARTUP: 1-3 CHANGE TRAINER OPTIONS.")
    Line("V SELECTS YOUR SAVE/LOAD DRIVE.")
    Line("ALL TRAINERS BEGIN OFF OR DEFAULT.")
    Line("")
    Line("ORIGINAL MENUS USE JOYSTICK PORT 1:")
    Line("MOVE THE BALL CURSOR, FIRE CONFIRMS.")
    Line("THE FIRST CHARACTER IS NORMALLY HUMAN.")
    Line("SELECT COMPUTER FOR AN AI OPPONENT.")
    Line("")
    Line("THIS GUIDE: SPACE OR RIGHT = NEXT PAGE")
    Line("LEFT = PREVIOUS PAGE, ALSO JOYSTICK 2.")
    Line("FIRE, RETURN OR D = BACK TO THE MENU.")
    .byte 0

docs_page_1:
    Title("2. CHOOSING A GAME")
    Line("TRAINING LETS YOU PRACTISE SINGLES")
    Line("OR DOUBLES WITH HUMAN OR COMPUTER")
    Line("PLAYERS. CHOOSE RACQUETS, MATCH")
    Line("LENGTH AND COURT SURFACE.")
    Line("")
    Line("WORLD TOURNAMENT CHANGES YOUR")
    Line("RANKING. TOURNAMENT MAKES A SEPARATE")
    Line("COMPETITION WITH ITS OWN PROGRESS.")
    Line("")
    Line("FOR EXTRA HUMAN PLAYERS, ASSIGN THE")
    Line("PORTS REQUESTED BY THE GAME. FOUR")
    Line("JOYSTICKS NEED A COMPATIBLE ADAPTER.")
    Line("")
    Line("DURING PLAY: RUN/STOP PAUSES.")
    Line("Q ENDS THE CURRENT MATCH EARLY.")
    .byte 0

docs_page_2:
    Title("3. THE STROKES")
    Line("THE COMPUTER RUNS YOUR PLAYER TOWARD")
    Line("THE BALL. YOU CONTROL THE SHOT.")
    Line("")
    Line("HOLD A DIRECTION FOR THE BACKSWING;")
    Line("RETURN THE STICK TO CENTRE TO HIT.")
    Line("")
    Line("UP     : SERVICE / ORDINARY STROKE")
    Line("LEFT   : STOP SHOT")
    Line("RIGHT  : TOPSPIN")
    Line("DOWN   : LOB")
    Line("")
    Line("FOREHAND OR BACKHAND IS AUTOMATIC.")
    Line("TIMING THE RELEASE CHANGES THE ANGLE.")
    Line("HOLD FIRE BEFORE THE BACKSWING AND")
    Line("THROUGH IMPACT FOR A LONGER SHOT.")
    Line("")
    Line("PRACTISE THE RELEASE TIMING FIRST.")
    .byte 0

docs_page_3:
    Title("4. SHOT TACTICS")
    Line("AN EARLIER OR LATER IMPACT SENDS THE")
    Line("BALL TOWARD DIFFERENT SIDES. THE")
    Line("FOREHAND/BACKHAND REVERSES THE ANGLE.")
    Line("")
    Line("A STOP SHOT DRAWS THE OPPONENT IN.")
    Line("TOPSPIN CARRIES THE BALL ON QUICKLY.")
    Line("A LOB CAN PASS AN OPPONENT AT THE NET.")
    Line("")
    Line("FOR A SMASH, WHEN YOUR PLAYER LOOKS")
    Line("UP AT A HIGH BALL, HOLD FIRE, PUSH UP")
    Line("AND RELEASE THE STICK.")
    Line("")
    Line("AT THE NET, AVOID FIRE FOR A SHORT")
    Line("VOLLEY. COURT SURFACES AFFECT BOUNCE")
    Line("AND SPEED, SO ADJUST YOUR TIMING.")
    .byte 0

docs_page_4:
    Title("5. TENNIS SCORING")
    Line("POINTS COUNT LOVE, 15, 30, 40, GAME.")
    Line("AT DEUCE, WIN TWO POINTS IN A ROW:")
    Line("ADVANTAGE, THEN GAME.")
    Line("")
    Line("A SET NORMALLY NEEDS SIX GAMES AND")
    Line("A TWO-GAME LEAD. AT 6-6, A TIE-BREAK")
    Line("DECIDES THE SET: REACH SEVEN POINTS")
    Line("WITH A TWO-POINT LEAD.")
    Line("")
    Line("SERVE DIAGONALLY INTO THE SERVICE")
    Line("BOX. TWO FAULTS LOSE THE POINT.")
    Line("A BALL ON A LINE IS IN. THE BALL MAY")
    Line("BOUNCE ONLY ONCE BEFORE YOUR RETURN.")
    Line("")
    Line("BEST OF THREE NEEDS TWO SETS TO WIN.")
    Line("BEST OF FIVE NEEDS THREE SETS TO WIN.")
    .byte 0

docs_page_5:
    Title("6. KEEPING YOUR PROGRESS")
    Line("AFTER STARTUP, YOU CAN KEEP PLAYING")
    Line("WITHOUT THE PROGRAM DISK.")
    Line("")
    Line("TO KEEP PROGRESS ACROSS RESETS, MOUNT")
    Line("A WRITABLE SAVE DISK ON THE DEVICE")
    Line("SELECTED WITH V BEFORE STARTING.")
    Line("")
    Line("WORLD TOURNAMENT USES RANKING FILE W.")
    Line("LOAD OLD RANKING RESTORES THAT FILE.")
    Line("TOURNAMENT USES SLOTS A, B AND C.")
    Line("USE ITS CONTINUE/SAVE CHOICES.")
    Line("")
    Line("MISSING OR INVALID SAVES LEAVE YOUR")
    Line("CURRENT DATA UNCHANGED.")
    Line("A RED BORDER SIGNALS A DISK ERROR.")
    Line("KEEP THE DISK WRITABLE WHEN SAVING.")
    Line("NEVER RESET WHILE A SAVE IS ACTIVE.")
    .byte 0

docs_page_6:
    Title("7. TRAINERS: STARTUP MENU")
    Line("1: NEVER LOSE A POINT")
    Line("   OFF / TEAM 1 / TEAM 2.")
    Line("2: WIN EVERY SET")
    Line("   OFF / TEAM 1 / TEAM 2.")
    Line("3: SETS TO WIN")
    Line("   DEFAULT / FIRST TO 1, 2 OR 3.")
    Line("")
    Line("TEAM 1 IS THE FIRST PLAYER OR PAIR.")
    Line("")
    Line("IF 1 AND 2 NAME DIFFERENT SIDES, THE")
    Line("SET OPTION DECIDES THE COMPLETED SET.")
    Line("DISPLAYED SCORES ARE ADJUSTED TO IT.")
    Line("")
    Line("FIRST TO THREE ALLOWS FIVE PLAYED")
    Line("SETS, THE ORIGINAL TABLE'S LIMIT.")
    .byte 0

docs_page_7:
    Title("8. TRAINERS: KEYS DURING PLAY")
    Line("THE KEYS WORK WHILE A RALLY OR A")
    Line("SERVE IS RUNNING. NO OPTION HAS TO BE")
    Line("SWITCHED ON IN THE STARTUP MENU.")
    Line("")
    Line("F1: NEVER LOSE A POINT")
    Line("    STEPS OFF / TEAM 1 / TEAM 2.")
    Line("    BORDER: RED / GREEN / CYAN.")
    Line("")
    Line("F3: WIN THE CURRENT POINT AT ONCE")
    Line("    FOR THE TEAM CHOSEN WITH F1, OR")
    Line("    FOR TEAM 1 IF F1 IS OFF. BEFORE")
    Line("    THE SERVE IT WAITS FOR THE SERVE.")
    Line("")
    Line("RELEASE A KEY BEFORE USING IT AGAIN.")
    Line("")
    Line("GUIDE WRITTEN FOR THIS EDITION.")
    Line("GAME: STARBYTE / OCEAN, 1989-1990.")
    .byte 0
