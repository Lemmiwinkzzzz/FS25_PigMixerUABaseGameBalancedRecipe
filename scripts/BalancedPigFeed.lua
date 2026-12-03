BalancedPigFeed = {}

local modName = g_currentModName
local recipeId = "balanced_pig_feed"
local ingredientGroups = {
    { title = "balancedPigFeedBase", crops = { "MAIZE", "SORGHUM" } },
    { title = "balancedPigFeedGrain", crops = { "WHEAT", "BARLEY" } },
    { title = "balancedPigFeedProtein", crops = { "SOYBEAN", "CANOLA", "SUNFLOWER" } },
    { title = "balancedPigFeedRoots", crops = { "POTATO", "SUGARBEET", "CARROT", "PARSNIP", "BEETROOT" } }
}

function BalancedPigFeed.prerequisitesPresent(specializations)
    return SpecializationUtil.hasSpecialization(PlaceableProductionPoint, specializations)
end

function BalancedPigFeed.registerEventListeners(placeableType)
    SpecializationUtil.registerEventListener(placeableType, "onLoad", BalancedPigFeed)
    SpecializationUtil.registerEventListener(placeableType, "onPostFinalizePlacement", BalancedPigFeed)
end

local function getGroups(production, storage)
    local inputsByType = {}
    for _, input in ipairs(production.inputs) do
        inputsByType[input.type] = input
    end

    local groups = {}
    for _, definition in ipairs(ingredientGroups) do
        local group = { title = definition.title, inputs = {}, amount = 0, capacity = 0 }
        for _, cropName in ipairs(definition.crops) do
            local fillType = g_fillTypeManager:getFillTypeIndexByName(cropName)
            local input = inputsByType[fillType]
            if input ~= nil then
                group.amount = group.amount + input.amount
                group.capacity = storage:getCapacity(fillType)
                table.insert(group.inputs, { source = input })
            end
        end
        groups[#groups + 1] = group
    end

    return groups
end

local function getGroupFillLevel(storage, group)
    local fillLevel = 0
    for _, crop in ipairs(group.inputs) do
        fillLevel = fillLevel + storage:getFillLevel(crop.source.type)
    end
    return fillLevel
end

local function getIncomingGroups(frame, list, section)
    if list ~= frame.detailsList or section ~= 1 then
        return nil
    end

    local production, point = frame:getSelectedProduction()
    if production == nil or point == nil or point.storage == nil or point.sortedInputFillTypes == nil then
        return nil
    end

    return production.balancedPigFeedGroups, production, point
end

local function getNumberOfItemsInSection(frame, superFunc, list, section)
    local count = superFunc(frame, list, section)
    if count ~= nil and count > 0 then
        local groups = getIncomingGroups(frame, list, section)
        if groups ~= nil then
            return #groups
        end
    end
    return count
end

local function restoreMaterialLabel(label)
    local original = label.balancedPigFeedLayout
    if original ~= nil then
        label.textMaxWidth = original.maxWidth
        label.textLayoutMode = original.layoutMode
        label.textMinSize = original.minSize
        label:setSize(original.width)
        label.balancedPigFeedLayout = nil
    end
end

local function setIncomingGroupLabel(cell, group)
    local label = cell:getAttribute("fillType")
    label.balancedPigFeedLayout = {
        width = label.size[1],
        maxWidth = label.textMaxWidth,
        layoutMode = label.textLayoutMode,
        minSize = label.textMinSize
    }
    -- The remaining width belongs to the native volume and percentage labels.
    label.textMaxWidth = nil
    label.textLayoutMode = TextElement.LAYOUT_MODE.RESIZE
    label.textMinSize = label.defaultTextSize * 0.6
    label:setSize(cell.absSize[1] * 0.64)

    local cropTitles = {}
    for _, crop in ipairs(group.inputs) do
        cropTitles[#cropTitles + 1] = g_fillTypeManager:getFillTypeTitleByIndex(crop.source.type)
    end
    local title = g_i18n:getText(group.title, modName)
    label:setText(string.format("%s (%s)", title, table.concat(cropTitles, ", ")))
end

local function populateIncomingGroup(frame, superFunc, list, section, index, cell, group, production, point)
    local fillType = group.inputs[1].source.type
    local storage = point.storage
    local stored = getGroupFillLevel(storage, group)
    local function getFillLevel(_, requestedType)
        if requestedType == fillType then
            return stored
        end
        return storage:getFillLevel(requestedType)
    end

    -- Give the native row a display-only view of this pool so its text, percentage,
    -- and bar are all derived from the same total. The live storage stays untouched.
    local displayStorage = setmetatable({
        getFillLevel = getFillLevel,
        getFreeCapacity = function(_, requestedType)
            return storage:getFreeCapacity(requestedType)
        end,
        fillLevels = setmetatable({ [fillType] = stored }, { __index = storage.fillLevels })
    }, { __index = storage })
    local displayFillTypes = { unpack(point.sortedInputFillTypes) }
    displayFillTypes[index] = fillType
    local displayPoint = setmetatable({
        sortedInputFillTypes = displayFillTypes,
        storage = displayStorage,
        getFillLevel = getFillLevel
    }, { __index = point })

    local selectedPoint = frame.selectedProductionPoint
    local getSelectedProduction = rawget(frame, "getSelectedProduction")
    frame.selectedProductionPoint = displayPoint
    frame.getSelectedProduction = function()
        return production, displayPoint
    end
    local ok, err = pcall(superFunc, frame, list, section, index, cell)
    frame.getSelectedProduction = getSelectedProduction
    frame.selectedProductionPoint = selectedPoint
    if not ok then
        error(err, 0)
    end

    setIncomingGroupLabel(cell, group)
end

local function configureStorage(storage, groups)
    local groupByFillType = {}
    for _, group in ipairs(groups) do
        for _, crop in ipairs(group.inputs) do
            groupByFillType[crop.source.type] = group
        end
    end

    local originalGetFreeCapacity = storage.getFreeCapacity
    storage.getFreeCapacity = function(instance, fillType)
        local group = groupByFillType[fillType]
        if group ~= nil then
            return math.max(0, group.capacity - getGroupFillLevel(instance, group))
        end
        return originalGetFreeCapacity(instance, fillType)
    end

    local restoringSave = false
    local originalLoad = storage.loadFromXMLFile
    storage.loadFromXMLFile = function(instance, ...)
        restoringSave = true
        local ok, result = pcall(originalLoad, instance, ...)
        restoringSave = false
        if not ok then
            error(result, 0)
        end
        return result
    end

    local originalSetFillLevel = storage.setFillLevel
    storage.setFillLevel = function(instance, fillLevel, fillType, fillInfo)
        local capacity = instance.capacities[fillType]
        if capacity == nil then
            return originalSetFillLevel(instance, fillLevel, fillType, fillInfo)
        end

        local oldLevel = instance:getFillLevel(fillType)
        if instance.isServer and not restoringSave and fillLevel > oldLevel then
            fillLevel = math.min(fillLevel, oldLevel + instance:getFreeCapacity(fillType))
        end

        if fillLevel <= capacity then
            return originalSetFillLevel(instance, fillLevel, fillType, fillInfo)
        end

        -- Keep existing stock above the new limit on load and while it drains.
        instance.capacities[fillType] = fillLevel
        local ok, result = pcall(originalSetFillLevel, instance, fillLevel, fillType, fillInfo)
        instance.capacities[fillType] = capacity
        if not ok then
            error(result, 0)
        end
        return result
    end
end

local function addRecipeText(template, layout, text, bold, maxLines)
    local row = template:clone(layout)
    row:getDescendantByName("icon"):delete()
    row:getDescendantByName("amount"):delete()

    local label = row:getDescendantByName("name")
    label.textBold = bold
    label.textAlignment = RenderText.ALIGN_LEFT
    label.textMaxWidth = nil
    label.textMaxNumLines = maxLines
    label:setPosition(0, label.position[2])
    label:setSize(row.size[1], label.size[2])
    label:setText(text)

    if maxLines > 1 then
        local _, lines = label:getTextHeight()
        if lines > 1 then
            row:setSize(row.size[1], row.size[2] * lines)
            label:setSize(label.size[1], label.size[2] * lines)
        end
    end
end

local function populateCellForItemInSection(frame, superFunc, list, section, index, cell)
    if list == frame.detailsList and cell.name == "fillTypeCell" then
        restoreMaterialLabel(cell:getAttribute("fillType"))
        local groups, production, point = getIncomingGroups(frame, list, section)
        local group = groups ~= nil and groups[index]
        if group and group.inputs[1] ~= nil then
            populateIncomingGroup(frame, superFunc, list, section, index, cell, group, production, point)
            return
        end
    end

    superFunc(frame, list, section, index, cell)
    if list ~= frame.detailsList or cell.name ~= "recipeCell" then
        return
    end

    local production = frame:getSelectedProduction()
    local groups = production ~= nil and production.balancedPigFeedGroups
    if not groups then
        return
    end

    local inputLayout = cell:getAttribute("inputLayout")
    local outputLayout = cell:getAttribute("outputLayout")
    local template = frame.recipeItemTemplate
    if inputLayout == nil or outputLayout == nil or template == nil then
        return
    end

    -- Replace the crop-level recipe with the quantities for one batch.
    for i = #inputLayout.elements, 1, -1 do
        inputLayout.elements[i]:delete()
    end
    for i = #outputLayout.elements, 1, -1 do
        outputLayout.elements[i]:delete()
    end

    local batchAmountText = "%dx %s"
    for _, group in ipairs(groups) do
        local title = g_i18n:getText(group.title, modName)
        addRecipeText(template, inputLayout, string.format(batchAmountText, group.amount, title), false, 2)
    end

    local output = production.outputs[1]
    local outputTitle = g_fillTypeManager:getFillTypeTitleByIndex(output.type)
    addRecipeText(template, outputLayout, string.format(batchAmountText, output.amount, outputTitle), true, 3)

    local height = math.max(inputLayout:invalidateLayout(), outputLayout:invalidateLayout())
    cell:setSize(cell.size[1], height)
    list.cellDatabase.recipeCell.size[2] = height
    cell:updateAnchorDeltas(true)
    list:buildSectionInfo()
end

if InGameMenuProductionFrame ~= nil and InGameMenuProductionFrame.populateCellForItemInSection ~= nil then
    InGameMenuProductionFrame.populateCellForItemInSection = Utils.overwrittenFunction(
        InGameMenuProductionFrame.populateCellForItemInSection, populateCellForItemInSection)
    if InGameMenuProductionFrame.getNumberOfItemsInSection ~= nil then
        InGameMenuProductionFrame.getNumberOfItemsInSection = Utils.overwrittenFunction(
            InGameMenuProductionFrame.getNumberOfItemsInSection, getNumberOfItemsInSection)
    end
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
    if point.owningPlaceable and production.status == ProductionPoint.PROD_STATUS.RUNNING then
        PigMixerMaterialFlow.recordDose(point.owningPlaceable, tickInputs)
    end
    return result
end

-- The production point exposes finished products to its normal output modes.
-- Expose raw stock at this specific load trigger while keeping the same farm
-- access policy, supported trailer compartments, and single stock ledger.
local function configurePickup(point, groups)
    local station = point.loadingStation
    local trigger = station and station.loadTriggers[1]
    local source = trigger and trigger.source
    if source == nil or trigger.balancedRawPickup then return end
    local raw = {}
    for _, group in ipairs(groups) do
        for _, crop in ipairs(group.inputs) do raw[crop.source.type] = true end
    end
    local storage = point.storage
    local pickup = {}
    function pickup:getIsFillAllowedToFarm(farmId)
        return source:getIsFillAllowedToFarm(farmId)
    end
    function pickup:getName() return source:getName() end
    function pickup:raiseActive()
        if source.raiseActive then source:raiseActive() end
    end
    function pickup:getSupportedFillTypes()
        local types = {}
        for id, value in pairs(source:getSupportedFillTypes() or {}) do types[id] = value end
        for id in pairs(raw) do types[id] = true end
        return types
    end
    function pickup:getAllFillLevels(farmId)
        local levels = {}
        for id, level in pairs(source:getAllFillLevels(farmId) or {}) do
            if not raw[id] then levels[id] = level end
        end
        if self:getIsFillAllowedToFarm(farmId) and station:hasFarmAccessToStorage(farmId, storage) then
            for id in pairs(raw) do
                local amount = storage:getFillLevel(id)
                if amount > 0 then levels[id] = amount end
            end
        end
        return levels
    end
    function pickup:addFillLevelToFillableObject(vehicle, index, fillType, requested, position, tool)
        if not raw[fillType] then
            return source:addFillLevelToFillableObject(vehicle, index, fillType, requested, position, tool)
        end
        local farmId = trigger:farmIdForFillableObject(vehicle)
        if not point.isServer or not self:getIsFillAllowedToFarm(farmId)
            or not station:hasFarmAccessToStorage(farmId, storage)
            or not vehicle:getFillUnitAllowsFillType(index, fillType) then return 0 end
        local available = storage:getFillLevel(fillType)
        local amount = math.min(available, requested, vehicle:getFillUnitFreeCapacity(index, fillType, farmId))
        if amount <= 0 then return 0 end
        local accepted = vehicle:addFillUnitFillLevel(farmId, index, amount, fillType, tool, position)
        if accepted > 0 then
            storage:setFillLevel(storage:getFillLevel(fillType) - accepted, fillType)
        end
        return accepted
    end
    trigger:setSource(pickup)
    trigger.balancedRawPickup = true
end

function BalancedPigFeed:onPostFinalizePlacement()
    local point = self.spec_productionPoint.productionPoint
    local production = point and point.productionsIdToObj[recipeId]
    if production and production.balancedPigFeedGroups then
        configurePickup(point, production.balancedPigFeedGroups)
    end
end

function BalancedPigFeed:onLoad()
    local point = self.spec_productionPoint.productionPoint
    if point == nil then
        return
    end

    local production = point.productionsIdToObj[recipeId]
    if production == nil or production.balancedPigFeedGroups ~= nil then
        return
    end

    local groups = getGroups(production, point.storage)
    production.balancedPigFeedGroups = groups
    configureStorage(point.storage, groups)
    if not self.isServer then
        return
    end

    local originalUpdate = point.updateProduction
    point.updateProduction = function(instance, ...)
        return updateProduction(instance, originalUpdate, production, groups, ...)
    end
end
