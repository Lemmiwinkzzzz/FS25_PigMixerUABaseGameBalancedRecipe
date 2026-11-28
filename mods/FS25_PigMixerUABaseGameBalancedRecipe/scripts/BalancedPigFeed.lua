BalancedPigFeed = {}

local recipeId = "balanced_pig_feed"
local cropNamesByGroup = {
    { "MAIZE", "SORGHUM" },
    { "WHEAT", "BARLEY" },
    { "SOYBEAN", "CANOLA", "SUNFLOWER" },
    { "POTATO", "SUGARBEET", "CARROT", "PARSNIP", "BEETROOT" }
}

function BalancedPigFeed.prerequisitesPresent(specializations)
    return SpecializationUtil.hasSpecialization(PlaceableProductionPoint, specializations)
end

function BalancedPigFeed.registerEventListeners(placeableType)
    SpecializationUtil.registerEventListener(placeableType, "onFinalizePlacement", BalancedPigFeed)
end

local function getGroups(production)
    local inputsByType = {}
    for _, input in ipairs(production.inputs) do
        inputsByType[input.type] = input
    end

    local groups = {}
    for _, cropNames in ipairs(cropNamesByGroup) do
        local group = { inputs = {}, amount = 0 }
        for _, cropName in ipairs(cropNames) do
            local fillType = g_fillTypeManager:getFillTypeIndexByName(cropName)
            local input = inputsByType[fillType]
            if input ~= nil then
                group.amount = group.amount + input.amount
                table.insert(group.inputs, { source = input })
            end
        end
        groups[#groups + 1] = group
    end

    return groups
end

-- Round a capacity expressed in liters down if converting back would exceed it.
local function getAvailableAmount(liters, cycles)
    local amount = liters / cycles
    if amount * cycles > liters then
        amount = amount * (1 - 1e-12)
    end
    return amount
end

local function updateProduction(point, originalUpdate, production, groups, ...)
    if point.lastUpdatedTime == nil or point.activeProductions[1] ~= production or not point.isOwned then
        return originalUpdate(point, ...)
    end

    -- Match the production point's elapsed-time and cycle calculation.
    local dt = math.min(math.max(g_time - point.lastUpdatedTime, 0), 30000)
    local minutes = dt * point.minuteFactorTimescaled * g_currentMission.environment.timeAdjustment
    local cycles = production.cyclesPerMinute * minutes
    if cycles <= 0 then
        return originalUpdate(point, ...)
    end

    local output = production.outputs[1]
    local nominalOutput = output.amount
    local outputAmount = nominalOutput
    for _, group in ipairs(groups) do
        local total = 0
        for _, crop in ipairs(group.inputs) do
            crop.available = getAvailableAmount(point:getFillLevel(crop.source.type), cycles)
            total = total + crop.available
        end
        if total <= 0 then
            -- Every crop in this category is empty; let the game show Missing Materials.
            return originalUpdate(point, ...)
        end
        outputAmount = math.min(outputAmount, total / group.amount * nominalOutput)
    end

    if not output.sellDirectly then
        local free = point.storage:getFreeCapacity(output.type)
        if free > 0 then
            outputAmount = math.min(outputAmount, getAvailableAmount(free, cycles))
        end
        -- Leave a full tank for the game to report as Out of Space.
    end

    local tickInputs = {}
    local outputFraction = outputAmount / nominalOutput
    for _, group in ipairs(groups) do
        local remaining = group.amount * outputFraction
        for _, crop in ipairs(group.inputs) do
            local amount = math.min(remaining, crop.available)
            if amount > 0 then
                local tickInput = {}
                for key, value in pairs(crop.source) do
                    tickInput[key] = value
                end
                tickInput.amount = amount
                tickInputs[#tickInputs + 1] = tickInput
                remaining = remaining - amount
            end
        end
    end

    -- Give the normal production update the selected crops for this tick only.
    local originalInputs = production.inputs
    production.inputs = tickInputs
    output.amount = outputAmount
    local ok, result = pcall(originalUpdate, point, ...)
    production.inputs = originalInputs
    output.amount = nominalOutput
    if not ok then
        error(result, 0)
    end
    return result
end

function BalancedPigFeed:onFinalizePlacement()
    if not self.isServer then
        return
    end

    local point = self.spec_productionPoint.productionPoint
    if point == nil then
        return
    end

    local production = point.productionsIdToObj[recipeId]
    if production == nil or point.balancedPigFeedInstalled then
        return
    end

    local groups = getGroups(production)
    local originalUpdate = point.updateProduction
    point.updateProduction = function(instance, ...)
        return updateProduction(instance, originalUpdate, production, groups, ...)
    end
    point.balancedPigFeedInstalled = true
end
