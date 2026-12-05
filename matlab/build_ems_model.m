
function build_ems_model()

% ============================================================
% CARBON-AWARE ENERGY MANAGEMENT SYSTEM
% SIMULINK MODEL BUILDER
% ============================================================

clc;

modelName = 'ems_carbon_aware';

% Close existing model
if bdIsLoaded(modelName)
    close_system(modelName, 0);
end

% Create new model
new_system(modelName);
open_system(modelName);

% Simulation configuration
set_param(modelName, ...
    'StopTime', '10', ...
    'SolverType', 'Fixed-step', ...
    'Solver', 'FixedStepDiscrete', ...
    'FixedStep', '0.1');

% ============================================================
% BLOCK 1: CONSTANT INPUT
% ============================================================

add_block( ...
    'simulink/Sources/Constant', ...
    [modelName '/Load Parameters'], ...
    'Value', '[12 0.45 12 0.35 25 55]', ...
    'Position', [80 100 220 150]);

% Input vector:
% 1 = Fan voltage (V)
% 2 = Fan current (A)
% 3 = Motor voltage (V)
% 4 = Motor current (A)
% 5 = Temperature (C)
% 6 = Humidity (%)

% ============================================================
% BLOCK 2: CLOCK
% ============================================================

add_block( ...
    'simulink/Sources/Clock', ...
    [modelName '/Simulation Time'], ...
    'Position', [80 230 120 260]);

% ============================================================
% BLOCK 3: MATLAB FUNCTION
% ============================================================

functionPath = [modelName '/EMS Model'];

add_block( ...
    'simulink/User-Defined Functions/MATLAB Function', ...
    functionPath, ...
    'Position', [350 100 540 250]);

script = [
"function y = ems_logic(u,t)"
"%#codegen"
""
"% Baseline fan parameters"
"fanVoltage = u(1);"
"fanCurrent = u(2);"
""
"% Baseline motor parameters"
"motorVoltage = u(3);"
"motorCurrent = u(4);"
""
"% Environmental parameters"
"temperature = u(5);"
"humidity = u(6);"
""
"% Baseline power"
"fanPower = fanVoltage * fanCurrent;"
"motorPower = motorVoltage * motorCurrent;"
""
"% Output vector"
"y = [fanVoltage, fanCurrent, fanPower, ..."
"     motorVoltage, motorCurrent, motorPower, ..."
"     temperature, humidity, t];"
""
"end"
];

rt = sfroot;
chart = rt.find( ...
    '-isa', 'Stateflow.EMChart', ...
    'Path', functionPath);

if isempty(chart)
    error('Could not locate the MATLAB Function block.');
end

chart.Script = strjoin(script, newline);

% ============================================================
% BLOCK 4: OUTPUT
% ============================================================

add_block( ...
    'simulink/Sinks/To Workspace', ...
    [modelName '/EMS Output'], ...
    'VariableName', 'emsOut', ...
    'SaveFormat', 'Timeseries', ...
    'Position', [680 140 830 190]);

% ============================================================
% BLOCK 5: SCOPE
% ============================================================

add_block( ...
    'simulink/Sinks/Scope', ...
    [modelName '/EMS Scope'], ...
    'Position', [680 260 830 310]);

% ============================================================
% CONNECT BLOCKS
% ============================================================

add_line(modelName, ...
    'Load Parameters/1', ...
    'EMS Model/1', ...
    'autorouting', 'on');

add_line(modelName, ...
    'Simulation Time/1', ...
    'EMS Model/2', ...
    'autorouting', 'on');

add_line(modelName, ...
    'EMS Model/1', ...
    'EMS Output/1', ...
    'autorouting', 'on');

add_line(modelName, ...
    'EMS Model/1', ...
    'EMS Scope/1', ...
    'autorouting', 'on');

% ============================================================
% SAVE MODEL
% ============================================================

save_system(modelName);

disp('==========================================');
disp('EMS SIMULINK MODEL CREATED SUCCESSFULLY');
disp(['Model: ' modelName '.slx']);
disp('==========================================');

open_system(modelName);

end
