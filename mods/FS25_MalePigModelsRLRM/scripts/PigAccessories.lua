-- Fit RLRM's existing tags and monitor to the six replacement pig rigs.
local modDirectory = g_currentModDirectory
local listener = {}

local function install()
    if listener.installed then
        return
    end

    local rlrm = FS25_RealisticLivestockRM
    local addons = rlrm and rlrm.RLVisualAddons
    if addons == nil then
        return
    end

    local getModelSpec = addons.getModelSpec
    addons.getModelSpec = function(visualData)
        local model = visualData and visualData.visualAnimal
        local filename = model and model.filename
        if filename ~= nil and filename:sub(1, #modDirectory) == modDirectory then
            local placements = MalePigAccessoryPlacements[filename:sub(#modDirectory + 1)]
            if placements ~= nil then
                return { placements = placements }, filename
            end
        end
        return getModelSpec(visualData)
    end
    listener.installed = true
end

function listener:loadMap()
    install()
end

install()
addModEventListener(listener)
