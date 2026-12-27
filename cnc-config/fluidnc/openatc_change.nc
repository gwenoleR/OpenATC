; OpenATC modular - tool change macro for FluidNC
; MIT License - sequence and default values derived from OpenATC, Copyright (c) 2025 sn3ro
; One file, one setting for the number of pockets. All positions are MACHINE coordinates in mm.
; NOT YET RUN ON A REAL MACHINE. First tests: no cutter, hand on the emergency stop.
; FluidNC refuses any line longer than 127 characters, comment included. In messages it drops the character after a value.

; ===================== SETTINGS =====================
#<configured> = 0          ; set to 1 once every value below is yours
#<pockets> = 2             ; number of pockets: 1, 2, 3 ...
; Calibration on two points: measure the FIRST and the LAST pocket, the others are placed between them.
; The row may be slightly skewed. After adding a pocket, measure the new last one.
#<p1_x> = 200              ; centre of pocket 1
#<p1_y> = 50
#<pn_x> = 300              ; centre of the last pocket (not used with a single pocket)
#<pn_y> = 50
#<pitch> = 100             ; design pitch, only used to check the two points (2 mm allowed per joint)
#<front> = 120             ; signed distance from the row to the free lane used to reach it
#<z_safe> = -1             ; the longest cutter clears the whole block here (head: 114 mm above the table)
#<z_touch> = -60           ; spindle nose without nut just touches the top of a pocket
#<manual_x> = 300          ; position for manual changes
#<manual_y> = 300
#<spindle_stop> = 8        ; seconds the spindle needs to stop from full speed, measured, plus a margin
; Presence sensor: one infrared beam along the row, beside the axis of the pockets. It sees the nut, not the cutter
#<sensor> = 1              ; 0 = none, the operator confirms by eye
#<sensor_input> = 0        ; n of user_inputs digitalN_pin
#<beam_cut> = 0            ; value read when the beam is interrupted (0 for an Adafruit 2168)
#<z_beam> = -47            ; end of the spindle nose, without nut, at the height of the beam (see the README)
#<nut_check> = 6           ; nose this high above the beam: a nut cuts it, a bare spindle does not
#<seat_check> = 16         ; nose this high above the beam: only a nut that is not fully screwed on still cuts it
#<well_x> = -76.6          ; from pocket 1 to the funnel of the head, where a forgotten tool can go down safely
#<well_y> = 24             ; (turn both with the row: these values are for a row along +X, head on the left)
#<unload_tries> = 2
; Tool length, on the tool setter of the head
#<measure> = 1             ; 1 = measure after each change, 0 = no tool setter
#<setter_x> = 67           ; 133 mm from pocket 1 on the printed head
#<setter_y> = 50
#<setter_z> = -1           ; probing starts here: the longest cutter must still be above the setter
#<setter_travel> = 23      ; the shortest cutter must reach the setter, a bare nut must NOT: this finds a missing cutter
#<setter_tol> = 0.1       ; largest difference allowed between the two slow readings
; Option wired to an analog output (user_outputs analogN_pin in FluidNC). See the README before enabling it
#<lamp> = -1               ; amber LED: number of its output, -1 = none. Steady = changing, blinking = stopped here
; Tightening: OpenATC values, to be tuned without cutter
#<rpm_engage> = 200
#<rpm_tighten> = 650
#<rpm_release> = 400
#<rpm_settle> = 300
#<rpm_unscrew> = 750
#<tighten_cycles> = 2
; =================== END SETTINGS ===================

#<target> = #<_selected_tool>
#<held> = #<_current_tool>
#<old_metric> = #<_metric>
#<old_absolute> = #<_absolute>
#<old_feed> = #<_feed>
#<old_rpm> = #<_rpm>
#<nut> = 0
#<try> = 0
#<px> = 0
#<py> = 0
#<step_x> = 0
#<step_y> = 0
#<over> = 0
#<sure> = 0
#<at_row> = 0
#<trigger> = 0
#<length> = 0
; _oatc_done = 1 only when the last change went to its end since power-up
o101 if [EXISTS[#<_oatc_done>] EQ 0]
#<_oatc_done> = 0
o101 endif

o110 if [#<configured> NE 1]
o900 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o900 endif
G4 P0.1
(print,OpenATC STOP: settings not filled in)
o111 alarm [3]
G4 P0.1
o110 endif
o120 if [[#<sensor> EQ 1] AND [[#<z_beam> + #<seat_check>] GT #<z_safe>]]
o901 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o901 endif
G4 P0.1
(print,OpenATC STOP: the beam is too high for z_safe)
o121 alarm [3]
G4 P0.1
o120 endif
o122 if [#<pockets> GT 1]
#<step_x> = [[#<pn_x> - #<p1_x>] / [#<pockets> - 1]]
#<step_y> = [[#<pn_y> - #<p1_y>] / [#<pockets> - 1]]
#<step2> = [#<step_x> * #<step_x> + #<step_y> * #<step_y>]
o123 if [[#<step2> LT [[#<pitch> - 2] * [#<pitch> - 2]]] OR [#<step2> GT [[#<pitch> + 2] * [#<pitch> + 2]]]]
o902 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o902 endif
G4 P0.1
(print,OpenATC STOP: first and last pocket positions do not fit the number of pockets)
o124 alarm [3]
G4 P0.1
o123 endif
o122 endif
#<along_x> = [[#<step_x> * #<step_x>] GE [#<step_y> * #<step_y>]]
o125 if [#<along_x> EQ 1]
#<lane> = [#<p1_y> + #<front>]
o125 else
#<lane> = [#<p1_x> + #<front>]
o125 endif

; Every stop starts with G4: an alarm drops the moves that are still waiting, so let the Z reach its safe height first.

; ---------- 0. CAN THE Z ZERO BE TRUSTED? ----------
; A tool measured by this macro always has a length offset of about -20 mm or lower, never 0. No offset = not measured,
; or forgotten by a reset. A program run without its offset then stays too high instead of cutting too deep.
; A Z zero set while there is no offset is wrong for every measured tool.
#<unit> = 1
o140 if [#<old_metric> EQ 0]
#<unit> = 25.4
o140 endif
#<zero> = [[#[5203 + 20 * #5220] + #5213] * #<unit>]
#<offset> = [[#<_abs_z> - #<_z>] * #<unit> - #<zero>]
#<lost> = 0
#<doubt> = 0
o141 if [EXISTS[#<_oatc_zero>] EQ 0]
#<_oatc_zero> = 99999
o141 endif
o142 if [[#<measure> EQ 1] AND [#<offset> GT -1]]
o143 if [#<held> GT 0]
#<lost> = 1
o143 endif
; Not the zero seen at the end of the last change: it was set since then, or the controller has just been switched on
o144 if [[[#<zero> - #<_oatc_zero>] GT 0.005] OR [[#<_oatc_zero> - #<zero>] GT 0.005]]
#<doubt> = 1
o144 endif
o142 endif

; FluidNC forgets the tool at each power-up or reset and reports -1
o130 if [#<held> LT 0]
#<_oatc_done> = 0
o904 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o904 endif
G4 P0.1
(print,OpenATC STOP: unknown tool in the spindle. Look at it then send M61 Qn - n is its number or 0 if empty)
o131 alarm [3]
G4 P0.1
o130 endif

; The Z zero was probably set with the tool in the spindle, before any measurement: the next tool would cut far too deep
o150 if [[[#<lost> EQ 1] AND [#<doubt> EQ 1]] AND [[#<target> GT 0] AND [#<target> NE #<held>]]]
o903 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o903 endif
G4 P0.1
(print,OpenATC STOP: tool %d#<held>: not measured, Z zero not safe. Send M61 Q%d#<held>, run this macro and set Z zero again)
o151 alarm [3]
G4 P0.1
o150 endif

; Same tool, but no length: only measure it
o200 if [[#<target> NE #<held>] OR [#<lost> EQ 1]]
M5
M9
G21 G90
G53 G0 Z#<z_safe>
o205 if [#<lamp> GE 0]
M68 E#<lamp> Q100
o205 endif
; Always wait: the program may have sent M5 just before M6, with the spindle still turning
G4 P#<spindle_stop>
; First change since power-up, or last change interrupted: a wrong tool number would cause a crash
o210 if [#<_oatc_done> NE 1]
(print,OpenATC: check that the spindle holds tool %d#<held>. Resume if true or else stop and send M61 Qn. 0 means no nut)
M0
o210 endif
#<_oatc_done> = 0

; ---------- 1. DOES THE SPINDLE MATCH THE TOOL NUMBER? ----------
; Tool of the row: read above its own pocket, on the way. Otherwise above the well of the head
o220 if [#<sensor> EQ 1]
#<px> = [#<p1_x> + #<well_x>]
#<py> = [#<p1_y> + #<well_y>]
o221 if [[#<held> GT 0] AND [#<held> LE #<pockets>]]
#<over> = #<held>
#<px> = [#<p1_x> + [#<held> - 1] * #<step_x>]
#<py> = [#<p1_y> + [#<held> - 1] * #<step_y>]
o221 endif
o222 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<px>
o222 else
G53 G0 X#<lane>
G53 G0 Y#<py>
o222 endif
G53 G0 X#<px> Y#<py>
#<at_row> = 1
G4 P0.2
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
o223 if [#<nut> EQ 1]
o906 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o906 endif
G4 P0.1
(print,OpenATC STOP: beam blocked or sensor off)
o224 alarm [3]
G4 P0.1
o223 endif
G53 G0 Z[#<z_beam> + #<nut_check>]
G4 P0.2
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
G53 G0 Z#<z_safe>
o225 if [#<nut> NE [#<held> GT 0]]
o907 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o907 endif
G4 P0.1
(print,OpenATC STOP: tool number and spindle do not match: tool %d#<held>? Send M61 Qn)
o226 alarm [3]
G4 P0.1
o225 endif
#<sure> = 1
o220 endif

o201 if [#<target> NE #<held>]
; ---------- 2. PUT THE CURRENT TOOL AWAY ----------
o300 if [#<held> GT 0]
#<nut> = 1
#<try> = 0
o330 while [[#<nut> EQ 1] AND [#<try> LT #<unload_tries>]]
#<try> = [#<try> + 1]
o310 if [#<held> GT #<pockets>]
o311 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<manual_x>
o311 else
G53 G0 X#<lane>
G53 G0 Y#<manual_y>
o311 endif
G53 G0 X#<manual_x> Y#<manual_y>
#<at_row> = 0
(print,OpenATC by hand: remove tool %d#<held>, then resume)
M0
#<nut> = 0
#<over> = 0
#<sure> = 0
o310 else
#<px> = [#<p1_x> + [#<held> - 1] * #<step_x>]
#<py> = [#<p1_y> + [#<held> - 1] * #<step_y>]
o313 if [#<over> NE #<held>]
o312 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<px>
o312 else
G53 G0 X#<lane>
G53 G0 Y#<py>
o312 endif
o313 endif
#<over> = #<held>
G53 G0 X#<px> Y#<py>
#<at_row> = 1
G53 G1 Z[#<z_touch> + 6] F900
G53 G1 Z[#<z_touch> + 3.5] F900
M3 S#<rpm_settle>
G4 P0.3
M5
G4 P0.3
M4 S#<rpm_settle>
G4 P0.3
M5
G53 G1 Z[#<z_touch> - 7.5] F900
M4 S#<rpm_unscrew>
G4 P2
G53 G1 Z[#<z_touch> - 18.5] F2400
G4 P0.05
M5
o340 if [#<sensor> EQ 1]
G53 G0 Z[#<z_beam> + #<nut_check>]
G4 P0.5
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
G53 G0 Z#<z_safe>
o340 else
G53 G0 Z#<z_safe>
G4 P0.5
(print,OpenATC tool %d#<held>: check that it is in its pocket then resume)
M0
#<nut> = 0
o340 endif
o310 endif
o330 endwhile
o350 if [#<nut> EQ 1]
o908 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o908 endif
G4 P0.1
(print,OpenATC STOP: tool %d#<held>: not released)
o351 alarm [3]
G4 P0.1
o350 endif
M61 Q0
o300 endif

; ---------- 3. TAKE THE NEW TOOL ----------
o400 if [#<target> GT 0]
o410 if [#<target> GT #<pockets>]
o411 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<manual_x>
o411 else
G53 G0 X#<lane>
G53 G0 Y#<manual_y>
o411 endif
G53 G0 X#<manual_x> Y#<manual_y>
#<at_row> = 0
(print,OpenATC by hand: mount tool %d#<target>, then resume)
M0
o410 else
; Never go down on a pocket without knowing that the spindle is empty
o414 if [[#<sensor> EQ 1] AND [#<sure> EQ 0]]
#<px> = [#<p1_x> + #<well_x>]
#<py> = [#<p1_y> + #<well_y>]
o415 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<px>
o415 else
G53 G0 X#<lane>
G53 G0 Y#<py>
o415 endif
G53 G0 X#<px> Y#<py>
#<at_row> = 1
G4 P0.2
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
o416 if [#<nut> EQ 1]
o909 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o909 endif
G4 P0.1
(print,OpenATC STOP: beam blocked or sensor off)
o417 alarm [3]
G4 P0.1
o416 endif
G53 G0 Z[#<z_beam> + #<nut_check>]
G4 P0.2
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
G53 G0 Z#<z_safe>
o418 if [#<nut> EQ 1]
o910 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o910 endif
G4 P0.1
(print,OpenATC STOP: there is still a tool in the spindle)
o419 alarm [3]
G4 P0.1
o418 endif
o414 endif
#<px> = [#<p1_x> + [#<target> - 1] * #<step_x>]
#<py> = [#<p1_y> + [#<target> - 1] * #<step_y>]
o413 if [#<over> NE #<target>]
o412 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<px>
o412 else
G53 G0 X#<lane>
G53 G0 Y#<py>
o412 endif
o413 endif
G53 G0 X#<px> Y#<py>
#<at_row> = 1
G53 G1 Z[#<z_touch> + 16] F2400
M3 S#<rpm_engage>
G53 G1 Z[#<z_touch> - 5.5] F200
o440 repeat [#<tighten_cycles>]
M3 S#<rpm_tighten>
G4 P1.2
G53 G1 Z[#<z_touch> - 16.5] F2400
G4 P0.1
M5
G53 G1 Z[#<z_touch> - 5.5] F2400
M4 S#<rpm_release>
G4 P0.4
M5
o440 endrepeat
o450 if [#<sensor> EQ 1]
G53 G0 Z[#<z_beam> + #<nut_check>]
G4 P0.5
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
o452 if [#<nut> EQ 0]
G53 G0 Z#<z_safe>
o911 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o911 endif
G4 P0.1
(print,OpenATC STOP: tool %d#<target>: not picked up)
o453 alarm [3]
G4 P0.1
o452 endif
G53 G0 Z[#<z_beam> + #<seat_check>]
G4 P0.2
M66 P#<sensor_input> L0
#<nut> = [#5399 EQ #<beam_cut>]
o454 if [#<nut> EQ 1]
G53 G0 Z#<z_safe>
o912 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o912 endif
G4 P0.1
(print,OpenATC STOP: nut %d#<target>: not fully screwed on or the beam is blocked)
o455 alarm [3]
G4 P0.1
o454 endif
G53 G0 Z#<z_safe>
o450 else
G53 G0 Z#<z_safe>
(print,OpenATC tool %d#<target>: check that it is held then resume)
M0
o450 endif
o410 endif
o400 endif
M61 Q#<target>
o201 endif

; Leave the row through the free lane
o460 if [#<at_row> EQ 1]
o461 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
o461 else
G53 G0 X#<lane>
o461 endif
o460 endif

; ---------- 4. TOOL LENGTH ----------
; The offset is counted from a fixed height, not from the first tool: the Z zero stays right after a reset or a power-up,
; once the machine is homed. If you change z_safe or move the tool setter, set the Z zero again.
o500 if [[#<target> GT 0] AND [#<measure> EQ 1]]
o501 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
G53 G0 X#<setter_x>
o501 else
G53 G0 X#<lane>
G53 G0 Y#<setter_y>
o501 endif
G53 G0 X#<setter_x> Y#<setter_y>
G91
; The contact must be closed BEFORE going down: a cut wire, a missing plug or a stuck button reads as pressed
G38.3 Z-0.5 F150
G90
o502 if [#5070 EQ 1]
o913 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o913 endif
G4 P0.1
(print,OpenATC STOP: tool setter open - check its cable and that the button moves freely)
o503 alarm [3]
G4 P0.1
o502 endif
G53 G0 Z#<setter_z>
G91
G38.3 Z[0 - #<setter_travel>] F150
o506 if [#5070 EQ 0]
G90
G53 G0 Z#<z_safe>
o914 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o914 endif
G4 P0.1
(print,OpenATC STOP: no contact on the tool setter - is there a cutter in the nut?)
o507 alarm [3]
G4 P0.1
o506 endif
G0 Z3
G38.2 Z-5 F25
#<first> = #5063
G0 Z3
G38.2 Z-5 F25
#<second> = #5063
#<trigger> = #5063
G90
G53 G0 Z#<z_safe>
o504 if [[[#<first> - #<second>] GT #<setter_tol>] OR [[#<second> - #<first>] GT #<setter_tol>]]
o915 if [#<lamp> GE 0]
M68 E#<lamp> Q50
o915 endif
G4 P0.1
(print,OpenATC STOP: the two length readings differ - clean the button or replace it)
o505 alarm [3]
G4 P0.1
o504 endif
#<length> = [#<trigger> - #<z_safe> - 20]
o511 if [#<along_x> EQ 1]
G53 G0 Y#<lane>
o511 else
G53 G0 X#<lane>
o511 endif
o500 endif

; ---------- 5. RESTORE ----------
o630 if [#<lamp> GE 0]
M68 E#<lamp> Q0
o630 endif
o610 if [#<old_metric> EQ 0]
G20
o610 endif
o600 if [#<old_feed> GT 0]
F#<old_feed>
o600 endif
; The spindle is stopped: this only puts the programmed speed back for the next M3
S#<old_rpm>
o620 if [#<old_absolute> EQ 0]
G91
o620 endif
; The new length counts from here
o650 if [#<target> EQ 0]
G49
o650 elseif [#<measure> EQ 1]
G43.1 Z[#<length> / #<unit>]
o650 endif
; Last chance before cutting
o640 if [[#<doubt> EQ 1] AND [#<target> GT 0]]
(print,OpenATC tool %d#<target>: measured. Was the Z zero set with a measured tool?)
(print,OpenATC: if not then stop the program and set it again. Resume if it was or if no program is running)
M0
o640 endif
o641 if [[#<doubt> EQ 0] OR [#<target> GT 0]]
#<_oatc_zero> = #<zero>
o641 endif
#<_oatc_done> = 1
(print,OpenATC tool %d#<target>: ready)
o200 endif
