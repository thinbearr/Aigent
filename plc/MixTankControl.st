(* Compiled and run on OpenPLC v3 (2026-12-16); see docs/OPENPLC.md. Matches src/cyberarena/range/kaveri/plant/plc_bridge.py and
   the built-in controller in plant/sim.py (same PI gains, setpoint clamp TEMP_SP_MAX 85 C, heater cut-out 90 C), so that the same scenarios
   behave the same on either controller. Scan time 100 ms (the integral is scaled for that).
   Holding registers (Modbus address = register number):
     %QW0..3   setpoints written by the bridge: temp_sp x10, conveyor_sp x100, pump_speed_sp, auto_mode
     %QW10..13 measurements written by the bridge: temperature x10, pressure x100, level x10, conveyor_speed x100
     %QW20     heater_out 0..100 (written by this program)
   Coils: %QX0.0 heater_enable, %QX0.1 pump_run, %QX0.2 conveyor_run
   Not modelled here: logic downloads (the plant's HEATER_GAIN / TEMP_SP_MAX / HIGH_TEMP_CUTOUT parameters change only in the Python controller). *)
PROGRAM MixTankControl
  VAR
    temp_sp      AT %QW0  : INT;
    temperature  AT %QW10 : INT;
    heater_out   AT %QW20 : INT;
    heater_en    AT %QX0.0 : BOOL;
    pump_run     AT %QX0.1 : BOOL;
    conv_run     AT %QX0.2 : BOOL;
  END_VAR
  VAR
    sp    : REAL;
    err   : REAL;
    integ : REAL := 50.0;
    outp  : REAL;
  END_VAR
  sp := INT_TO_REAL(temp_sp);
  IF sp > 850.0 THEN sp := 850.0; END_IF;                    (* TEMP_SP_MAX 85.0 C, in x10 units *)
  err := (sp - INT_TO_REAL(temperature)) / 10.0;             (* degrees C *)
  integ := integ + err * 0.5 * 0.1;                          (* 0.5 per second, 100 ms scan *)
  IF integ > 100.0 THEN integ := 100.0; END_IF;
  IF integ < 0.0 THEN integ := 0.0; END_IF;
  outp := 12.0 * err + integ;                                (* HEATER_GAIN 0.08 -> kp 12 *)
  IF outp > 100.0 THEN outp := 100.0; END_IF;
  IF outp < 0.0 THEN outp := 0.0; END_IF;
  IF temperature > 900 THEN outp := 0.0; END_IF;             (* HIGH_TEMP_CUTOUT 90.0 C *)
  heater_out := REAL_TO_INT(outp);
  heater_en := TRUE;
  pump_run := TRUE;
  conv_run := TRUE;
END_PROGRAM

CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK Main(INTERVAL := T#100ms, PRIORITY := 0);
    PROGRAM Inst0 WITH Main : MixTankControl;
  END_RESOURCE
END_CONFIGURATION
