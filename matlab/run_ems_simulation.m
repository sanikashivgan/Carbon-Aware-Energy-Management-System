
%% ============================================================
% CARBON-AWARE ENERGY MANAGEMENT SYSTEM
% MATLAB / SIMULINK TELEMETRY RUNNER
% SEM 5 PROJECT
%
% MATLAB -> Cloudflare Tunnel -> Flask Bridge
%
% Electrical values are simulated reference data.
% They are NOT live INA226/INA219 measurements.
% ============================================================

clc;
clearvars;

%% 1. CONFIGURATION

baseUrl = 'https://YOUR-CURRENT-CLOUDFLARE-URL';

settingsUrl  = [baseUrl '/api/simsettings'];
telemetryUrl = [baseUrl '/api/simdata'];
healthUrl    = [baseUrl '/api/health'];

modelName = 'ems_carbon_aware';
stopTime = '10';  % Start with a short demonstration.

%% 2. SIMULATION KEY

simKey = input('Enter your EMS simulation key: ', 's');

if isempty(strtrim(simKey))
    error('Simulation key cannot be empty.');
end

opts = weboptions( ...
    'Timeout', 20, ...
    'HeaderFields', {'X-EMS-SIM-KEY', simKey});

%% 3. CHECK CONNECTION

fprintf('\nChecking Flask bridge...\n');

try
    health = webread(healthUrl, weboptions('Timeout', 20));
    disp(health);
catch ME
    error('Bridge connection failed: %s', ME.message);
end

%% 4. CHECK SIMULATION AUTHENTICATION

fprintf('\nChecking simulation key...\n');

try
    settings = webread(settingsUrl, opts);
    disp(settings);
catch ME
    error('Simulation authentication failed: %s', ME.message);
end

%% 5. BUILD OR LOAD MODEL

modelFile = fullfile( ...
    fileparts(mfilename('fullpath')), ...
    [modelName '.slx']);

if ~isfile(modelFile)
    fprintf('\nBuilding Simulink model...\n');
    build_ems_model();
end

load_system(modelFile);

%% 6. RUN SIMULATION

fprintf('\nRunning Simulink model...\n');

simOut = sim(modelName, 'StopTime', stopTime);

%% 7. READ MODEL OUTPUT

try
    emsData = simOut.get('emsOut');
catch
    error('emsOut missing. Check the To Workspace block.');
end

signalData = emsData.Data;
time = emsData.Time(:);

% Expected output: N samples x 12 signals.
if size(signalData, 1) ~= numel(time) || ...
        size(signalData, 2) ~= 12

    error('Unexpected output dimensions. Data=%s, Time=%s', ...
        mat2str(size(signalData)), mat2str(size(time)));
end

fprintf('Simulation completed: %d samples.\n', numel(time));

%% 8. DEMONSTRATION PARAMETERS

gridFactor = 700;       % gCO2/kWh (illustrative)
tariff = 8;             % INR/kWh (illustrative)
carbonThreshold = 500;  % Illustrative threshold

%% 9. SEND TELEMETRY

fprintf('\nSending telemetry to dashboard...\n');

for k = 1:numel(time)

    % Read latest dashboard settings.
    try
        settings = webread(settingsUrl, opts);
        mode = upper(string(settings.mode));
    catch ME
        error('Could not read dashboard mode: %s', ME.message);
    end

    % Convert selected mode to model mode code.
    switch mode
        case "NORMAL"
            modeCode = 1;
        case "SAVING"
            modeCode = 2;
        case "CARBON"
            modeCode = 3;
        case "AUTO"
            modeCode = 4;
        otherwise
            error('Unsupported dashboard mode: %s', mode);
    end

    % Extract the 12 simulated signals.
    fanOn   = signalData(k, 1);
    motorOn = signalData(k, 2);

    fanV = signalData(k, 3);
    fanI = signalData(k, 4);
    fanP = signalData(k, 5);

    motorV = signalData(k, 6);
    motorI = signalData(k, 7);
    motorP = signalData(k, 8);

    totalP = signalData(k, 9);
    energy = signalData(k, 10);

    % Apply current mode to the reported sample.
    if modeCode == 4
        fanOn = 0;
        motorOn = 0;
        fanI = 0;
        fanP = 0;
        motorI = 0;
        motorP = 0;
        totalP = 0;
    elseif modeCode == 2
        motorOn = 0;
        motorI = 0;
        motorP = 0;
        totalP = fanP;
    elseif modeCode == 3 && gridFactor >= carbonThreshold
        motorOn = 0;
        motorI = 0;
        motorP = 0;
        totalP = fanP;
    end

    totalCurrent = (fanI + motorI);

    carbonG = energy * gridFactor;
    costINR = energy * tariff;

    % Bridge expects snake_case field names.
    payload = struct( ...
        'source', 'simulation', ...
        'simulation', true, ...
        'mode', char(mode), ...
        'fan_on', logical(fanOn), ...
        'motor_on', logical(motorOn), ...
        'fan_voltage', fanV, ...
        'fan_current', fanI * 1000, ...
        'fan_power', fanP, ...
        'motor_voltage', motorV, ...
        'motor_current', motorI * 1000, ...
        'motor_power', motorP, ...
        'energy_kwh', energy, ...
        'grid_factor_g_per_kwh', gridFactor, ...
        'tariff_per_kwh', tariff, ...
        'temperature_c', 25, ...
        'humidity_percent', 50);

    try
        response = webwrite(telemetryUrl, payload, opts);
    catch ME
        error('Telemetry failed at sample %d: %s', k, ME.message);
    end

    fprintf([ ...
        'Sample %d/%d | Time %.1f s | Mode %s | ' ...
        'Power %.2f W | Current %.3f A | ' ...
        'Energy %.6f kWh | Carbon %.3f g\n'], ...
        k, numel(time), time(k), char(mode), ...
        totalP, totalCurrent, energy, carbonG);

    if k < numel(time)
        pause(1);
    end
end

%% 10. FINISH

fprintf('\n============================================\n');
fprintf('EMS SIMULATION TRANSMISSION COMPLETED\n');
fprintf('Source: SIMULATION\n');
fprintf('============================================\n');
