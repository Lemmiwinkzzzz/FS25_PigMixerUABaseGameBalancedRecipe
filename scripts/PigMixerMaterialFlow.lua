-- Cosmetic routing and measured ingredient flow for this station.
PigMixerMaterialFlow = {}

local IDLE, RECEIVING, CHARGING, ELEVATING, RECOVERING = 0, 1, 2, 3, 4
local EFFECT_PATH = "placeable.pigMixerFlow"
local CLOSE_TIME, DOSE_TIME, GAP_TIME, EMPTY_TIME = 850, 11000, 850, 5800

function PigMixerMaterialFlow.prerequisitesPresent(specializations)
    return SpecializationUtil.hasSpecialization(PlaceableProductionPoint, specializations)
end

function PigMixerMaterialFlow.registerXMLPaths(schema)
    EffectManager.registerEffectXMLPaths(schema, EFFECT_PATH)
end

function PigMixerMaterialFlow.registerEventListeners(placeableType)
    for _, name in ipairs({"onLoad", "onFinalizePlacement", "onDelete", "onProductionStatusChanged",
        "onUpdate", "onReadStream", "onWriteStream", "onReadUpdateStream", "onWriteUpdateStream"}) do
        SpecializationUtil.registerEventListener(placeableType, name, PigMixerMaterialFlow)
    end
end

local function resolve(placeable, name)
    return I3DUtil.indexToObject(placeable.components, name, placeable.i3dMappings)
end

local function pose(flow)
    local crankAngle = flow.selector * math.rad(31)
    local c, s = math.cos(crankAngle), math.sin(crankAngle)
    local pinY, pinZ = .068 * c - .172 * s, .068 * s + .172 * c
    local axisAngle = math.atan2(.296, .271) - math.atan2(.364 - pinY, .443 - pinZ)
    for _, parts in ipairs(flow.linkages) do
        local x, y, z = getTranslation(parts.crank)
        setRotation(parts.crank, crankAngle, 0, 0)
        setTranslation(parts.rod, x, y + pinY, z + pinZ)
        setRotation(parts.rod, axisAngle, 0, 0)
        setRotation(parts.cylinder, axisAngle, 0, 0)
        setTranslation(parts.knife, 0, -.690 * flow.knife, 0)
    end
end

local function setDisplay(self, mode, crop)
    local f = self.pigMixerFlow
    if f.mode ~= mode or f.crop ~= crop then
        f.mode, f.crop = mode, crop
        if self.isServer then self:raiseDirtyFlags(f.dirtyFlag) end
        self:raiseActive()
    end
end

function PigMixerMaterialFlow:onLoad()
    local p = self.spec_productionPoint.productionPoint
    if p == nil then return end
    local flow = {point = p, mode = IDLE, crop = FillType.UNKNOWN, activeCrop = FillType.UNKNOWN,
        receiving = 0, elapsed = 0, totalDose = 0, doses = {}, linkages = {}, ladders = {},
        selector = 0, knife = 0, dirtyFlag = self:getNextDirtyFlag()}
    self.pigMixerFlow = flow
    flow.storage = p.storage
    flow.feed = g_fillTypeManager:getFillTypeIndexByName("PIGFOOD")
    flow.trigger = p.loadingStation and p.loadingStation.loadTriggers[1]
    if self.isClient then
        flow.outlet = resolve(self, "meteredReturnOutlet")
        flow.effects = g_effectManager:loadEffect(self.xmlFile, EFFECT_PATH, self.components, self, self.i3dMappings)
        for _, level in ipairs({"Near", "Far"}) do
            local parts = {crank = resolve(self, "selectorCrank" .. level), rod = resolve(self, "selectorRod" .. level),
                cylinder = resolve(self, "selectorCylinder" .. level), knife = resolve(self, "mixerKnife" .. level)}
            if parts.crank and parts.rod and parts.cylinder and parts.knife then
                table.insert(flow.linkages, parts)
            end
        end
    end
end

function PigMixerMaterialFlow:onFinalizePlacement()
    local f = self.pigMixerFlow
    if f == nil then return end
    if self.isClient and self.spec_ladders == nil then
        -- A productionPoint-derived type can omit the ladders specialization.
        for _, id in ipairs({"storeClimb", "liftClimb"}) do
            local node = resolve(self, id)
            if node ~= nil then table.insert(f.ladders, LadderTrigger.new(node)) end
        end
    end
    if self.isServer then
        f.listen = function(fillType, delta)
            if delta > 0 and fillType ~= f.feed then
                f.receiving = 1250
                self:raiseActive()
            end
        end
        f.point.storage:addFillLevelChangedListeners(f.listen)
        if f.trigger ~= nil then
            local function wake() self:raiseActive() end
            f.trigger.startLoading = Utils.appendedFunction(f.trigger.startLoading, wake)
            f.trigger.stopLoading = Utils.appendedFunction(f.trigger.stopLoading, wake)
        end
    end
end

-- Called after the normal production tick accepted the recipe. All fill-level
-- transactions remain with ProductionPoint and the native loading station.
function PigMixerMaterialFlow.recordDose(self, inputs)
    local f = self and self.pigMixerFlow
    if f == nil or not self.isServer then return end
    local total = 0
    for _, input in ipairs(inputs) do total = total + input.amount end
    if total > 0 then
        f.doses, f.totalDose = inputs, total
        self:raiseActive()
    end
end

function PigMixerMaterialFlow:onProductionStatusChanged(production, status)
    local f = self.pigMixerFlow
    if f == nil or not self.isServer then return end
    if status ~= ProductionPoint.PROD_STATUS.RUNNING then
        f.elapsed, f.totalDose, f.doses = 0, 0, {}
        setDisplay(self, IDLE, FillType.UNKNOWN)
    end
    self:raiseActive()
end

local function updateRoute(self, f, dt)
    local production = f.point.activeProductions[1]
    local running = production ~= nil and production.status == ProductionPoint.PROD_STATUS.RUNNING
    f.receiving = math.max(0, f.receiving - dt)
    local isRawLoad = f.trigger ~= nil and f.trigger.isLoading and f.trigger.selectedFillType ~= f.feed
    if isRawLoad or f.receiving > 0 then
        f.elapsed = 0
        setDisplay(self, isRawLoad and RECOVERING or RECEIVING, FillType.UNKNOWN)
        return true
    end
    if not running or f.totalDose <= 0 then
        f.elapsed = 0
        setDisplay(self, IDLE, FillType.UNKNOWN)
        return false
    end
    local length = CLOSE_TIME + DOSE_TIME + #f.doses * GAP_TIME + EMPTY_TIME
    f.elapsed = (f.elapsed + dt) % length
    local t = f.elapsed - CLOSE_TIME
    for _, input in ipairs(f.doses) do
        local duration = DOSE_TIME * input.amount / f.totalDose
        if t < duration then
            setDisplay(self, CHARGING, t >= 0 and input.type or FillType.UNKNOWN)
            return true
        end
        t = t - duration - GAP_TIME
    end
    setDisplay(self, t < 0 and CHARGING or ELEVATING, FillType.UNKNOWN)
    return true
end

local function approach(value, target, step)
    return value + math.max(-step, math.min(step, target - value))
end

local function updateEffect(f)
    if f.activeCrop ~= f.crop then
        if f.crop == FillType.UNKNOWN then
            g_effectManager:stopEffects(f.effects)
        else
            g_effectManager:setEffectTypeInfo(f.effects, f.crop)
            g_effectManager:startEffects(f.effects)
        end
        f.activeCrop = f.crop
    end
    if f.activeCrop == FillType.UNKNOWN then return end
    local distance = 2.406
    local storage = f.point.storage
    if f.outlet and storage.dynamicFillPlane and storage.dynamicFillPlaneBaseNode then
        local node = storage.dynamicFillPlaneBaseNode
        local x, y, z = localToLocal(f.outlet, node, 0, -.004, 0)
        local h = getFillPlaneHeightAtLocalPos(storage.dynamicFillPlane, x, z)
        if h ~= nil and h == h then distance = math.max(.02, math.min(distance, y - h)) end
    end
    for _, effect in ipairs(f.effects) do
        if effect.setDistance then effect:setDistance(distance, g_terrainNode) end
    end
end

function PigMixerMaterialFlow:onUpdate(dt)
    local f = self.pigMixerFlow
    if f == nil then return end
    local active = self.isServer and updateRoute(self, f, dt)
    if self.isClient then
        local targetKnife = f.mode == CHARGING and 1 or 0
        local targetSelector = (f.mode == ELEVATING or f.mode == RECOVERING) and 1 or 0
        if f.knife ~= targetKnife or f.selector ~= targetSelector then
            f.knife = approach(f.knife, targetKnife, dt / 780)
            f.selector = approach(f.selector, targetSelector, dt / 570)
            pose(f)
            active = true
        end
        if f.effects then updateEffect(f) end
        active = active or f.crop ~= FillType.UNKNOWN
    end
    if active then self:raiseActive() end
end

local function writeState(self, streamId)
    local f = self.pigMixerFlow
    streamWriteUIntN(streamId, f and f.mode or IDLE, 3)
    streamWriteUIntN(streamId, f and f.crop or FillType.UNKNOWN, FillTypeManager.SEND_NUM_BITS)
end

local function readState(self, streamId)
    local mode = streamReadUIntN(streamId, 3)
    local crop = streamReadUIntN(streamId, FillTypeManager.SEND_NUM_BITS)
    if self.pigMixerFlow then setDisplay(self, mode, crop) end
end

function PigMixerMaterialFlow:onWriteStream(streamId, connection)
    if not connection:getIsServer() then writeState(self, streamId) end
end
function PigMixerMaterialFlow:onReadStream(streamId, connection)
    if connection:getIsServer() then readState(self, streamId) end
end
function PigMixerMaterialFlow:onWriteUpdateStream(streamId, connection, dirtyMask)
    local f = self.pigMixerFlow
    if not connection:getIsServer() and streamWriteBool(streamId, f ~= nil and bitAND(dirtyMask, f.dirtyFlag) ~= 0) then
        writeState(self, streamId)
    end
end
function PigMixerMaterialFlow:onReadUpdateStream(streamId, timestamp, connection)
    if connection:getIsServer() and streamReadBool(streamId) then readState(self, streamId) end
end

function PigMixerMaterialFlow:onDelete()
    local f = self.pigMixerFlow
    if f == nil then return end
    if f.listen and f.storage then f.storage:removeFillLevelChangedListeners(f.listen) end
    if f.effects then g_effectManager:deleteEffects(f.effects) end
    for _, ladder in ipairs(f.ladders) do ladder:delete() end
    self.pigMixerFlow = nil
end
