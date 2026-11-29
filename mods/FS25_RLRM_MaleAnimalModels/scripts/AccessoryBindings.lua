local packDirectory = g_currentModDirectory
local listener = {}

function listener:install()
    if self.installed then return end
    local rlrm = FS25_RealisticLivestockRM
    local addons = rlrm ~= nil and rlrm.RLVisualAddons or nil
    if addons == nil then return end

    local original = addons.getModelSpec
    addons.getModelSpec = function(visualData)
        local model = visualData ~= nil and visualData.visualAnimal or nil
        local filename = model ~= nil and model.filename or ""
        if filename:sub(1, #packDirectory) == packDirectory then
            local models = RLRMMaleAccessoryPlacements[filename:sub(#packDirectory + 1)]
            local placements = models ~= nil and models[visualData.visualAnimalIndex] or nil
            if placements ~= nil then return { placements = placements }, filename end
        end
        return original(visualData)
    end
    self.installed = true
end

function listener:loadMap()
    self:install()
end

listener:install()
addModEventListener(listener)
