PigMixerSlideGate = {}

function PigMixerSlideGate.prerequisitesPresent(specializations)
    return SpecializationUtil.hasSpecialization(PlaceableProductionPoint, specializations)
end

function PigMixerSlideGate.registerEventListeners(placeableType)
    SpecializationUtil.registerEventListener(placeableType, "onLoad", PigMixerSlideGate)
    SpecializationUtil.registerEventListener(placeableType, "onUpdate", PigMixerSlideGate)
end

local function setSlidePosition(gate, fraction)
    gate.fraction = fraction
    local x = -0.64 * (1 - fraction)
    setTranslation(gate.nearNode, x, 0, 0)
    setTranslation(gate.farNode, x, 0, 0)
end

function PigMixerSlideGate:onLoad()
    if not self.isClient then
        return
    end

    local production = self.spec_productionPoint.productionPoint
    local station = production and production.loadingStation
    local trigger = station and station.loadTriggers[1]
    if trigger == nil then
        return
    end

    local gate = {
        nearNode = I3DUtil.indexToObject(self.components, "gateSlideNear", self.i3dMappings),
        farNode = I3DUtil.indexToObject(self.components, "gateSlideFar", self.i3dMappings),
        trigger = trigger
    }
    if gate.nearNode == nil or gate.farNode == nil then
        return
    end
    self.pigMixerSlideGate = gate
    setSlidePosition(gate, trigger.isLoading and 1 or 0)

    -- A load event already reaches all clients. Wake this placeable for the slide travel.
    local function wakeSlide()
        self:raiseActive()
    end
    trigger.startLoading = Utils.appendedFunction(trigger.startLoading, wakeSlide)
    trigger.stopLoading = Utils.appendedFunction(trigger.stopLoading, wakeSlide)
end

function PigMixerSlideGate:onUpdate(dt)
    local gate = self.pigMixerSlideGate
    if gate == nil then
        return
    end

    local target = gate.trigger.isLoading and 1 or 0
    if gate.fraction ~= target then
        local step = dt / 350
        local nextPosition = gate.fraction + math.max(-step, math.min(step, target - gate.fraction))
        setSlidePosition(gate, nextPosition)
        if gate.fraction ~= target then
            self:raiseActive()
        end
    end
end
