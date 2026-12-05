
%% Carbon-Aware EMS Simulation Runner
% Uses an existing Simulink model and sends telemetry to Flask.
% Does not rebuild or overwrite the existing model.

clearvars -except ans;
clc;

%% Configuration

bridgeURL = getenv("EMS_BRIDGE_URL");

if isempty(bridgeURL)
    bridgeURL = "http://127.0.0.1:5000";
end

simKey = getenv("EMS_SIM_KEY");

if isempty(simKey)
    error("Set EMS_SIM_KEY before running the simulation.");
end

modelName = "ems_carbon_aware";
stopTime = "10";

%% Check backend

healthURL = bridgeURL + "/api/health";

try
    webread(healthURL);
catch ME
    error("Cannot reach Flask backend: %s", ME.message);
end

%% Get simulation settings

settingsURL = bridgeURL + "/api/simsettings";

options = weboptions( ...
    "HeaderFields", {"X-EMS-SIM-KEY", simKey}, ...
    "Timeout", 10);

settings = webread(settingsURL, options);

mode = upper(string(settings.mode));

gridFactor = settings.gridFactor_g_per_kWh;
tariff = settings.tariff_per_kWh;
threshold = settings.carbonThreshold;

%% Check model

if ~bdIsLoaded(modelName)
    if isfile(modelName + ".slx")
        load_system(modelName);
    else
        error("Model %s.slx was not found. Restore your tested model first.", modelName);
    end
end

%% Run simulation

simOut = sim(modelName, "StopTime", stopTime);

try
    output = simOut.get("emsOut");
catch
    error("The model must export a timeseries named emsOut.");
end

if ~isa(output, "timeseries")
    error("emsOut must be a MATLAB timeseries.");
end

values = output.Data;
time = output.Time(:);

if ndims(values) > 2
    error("emsOut must contain a two-dimensional data matrix.");
end

if size(values, 2) < 8
    error("emsOut needs at least 8 columns.");
end

if size(values, 1) ~= numel(time)
    error("The timeseries data and time dimensions do not match.");
end

%% Apply operating mode

switch mode
    case "NORMAL"
        fanOn = true;
        motorOn = true;

    case "SAVING"
        fanOn = true;
        motorOn = false;

    case "CARBON"
        fanOn = true;
        motorOn = false;

    case "AUTO"
        fanOn = false;
        motorOn = false;

    otherwise
        error("Invalid operating mode: %s", mode);
end

%% Read simulated measurements

fanVoltage = values(:, 1);
fanCurrentA = values(:, 2);
fanPower = values(:, 3);

motorVoltage = values(:, 4);
motorCurrentA = values(:, 5);
motorPower = values(:, 6);

temperature = values(:, 7);
humidity = values(:, 8);

% Apply load state to measured/simulated power.
fanPower(~fanOn) = 0;
motorPower(~motorOn) = 0;

fanCurrentA(~fanOn) = 0;
motorCurrentA(~motorOn) = 0;

totalPower = fanPower + motorPower;

%% Calculate energy, carbon and cost

% Convert watts to kWh using seconds.
energyKWh = cumtrapz(time, totalPower) / 3600000;

carbonG = energyKWh .* gridFactor;
costINR = energyKWh .* tariff;

%% Send telemetry

dataURL = bridgeURL + "/api/simdata";

sendOptions = weboptions( ...
    "MediaType", "application/json", ...
    "HeaderFields", {"X-EMS-SIM-KEY", simKey}, ...
    "Timeout", 10);

fprintf("\nStarting EMS telemetry transmission...\n");

for k = 1:numel(time)

    payload = struct();

    payload.mode = char(mode);

    payload.fan_on = logical(fanOn);
    payload.motor_on = logical(motorOn);

    payload.fan_voltage = max(0, fanVoltage(k));
    payload.fan_current = max(0, fanCurrentA(k) * 1000);
    payload.fan_power = max(0, fanPower(k));

    payload.motor_voltage = max(0, motorVoltage(k));
    payload.motor_current = max(0, motorCurrentA(k) * 1000);
    payload.motor_power = max(0, motorPower(k));

    payload.energy_kwh = max(0, energyKWh(k));

    payload.grid_factor_g_per_kwh = gridFactor;
    payload.tariff_per_kwh = tariff;
    payload.carbon_threshold = threshold;

    payload.temperature_c = temperature(k);
    payload.humidity_percent = humidity(k);

    try
        response = webwrite(dataURL, payload, sendOptions);

        if mod(k, 10) == 0 || k == numel(time)
            fprintf( ...
                "Sample %d/%d | Mode: %s | Power: %.2f W | Energy: %.8f kWh\n", ...
                k, numel(time), mode, totalPower(k), energyKWh(k));
        end

    catch ME
        warning("Telemetry sample %d failed: %s", k, ME.message);
    end
end

%% Summary

fprintf("\n========== EMS SIMULATION SUMMARY ==========\n");
fprintf("Operating Mode : %s\n", mode);
fprintf("Fan            : %s\n", string(fanOn));
fprintf("Motor          : %s\n", string(motorOn));
fprintf("Final Power    : %.3f W\n", totalPower(end));
fprintf("Energy         : %.8f kWh\n", energyKWh(end));
fprintf("Carbon         : %.6f g CO2\n", carbonG(end));
fprintf("Estimated Cost : Rs. %.6f\n", costINR(end));
fprintf("=============================================\n");
