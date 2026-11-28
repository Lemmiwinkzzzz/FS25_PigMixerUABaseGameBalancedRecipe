-- Body selection for the staged Cow Breeds and Sheep Breeds models.
-- RLRM owns the animal data, visual age thresholds and event handling.
local packAssets = g_currentModDirectory .. "assets/"
local atlasParameter = "atlasInvSizeAndOffsetUV"
local stockBodies = {
    LOD0 = "body", LOD1 = "body", LOD2 = "body", cattleCalf = "calf",
    ["01_LOD0"] = "01_body", cattleCalfHighland = "body", Brahman = "body",
    water_buffalo = "water_buffalo_body", geo = "WaterBuffaloCalf",
    Hair = "WaterBuffaloCalf", BrahmanCalf = "brahmanBody"
}

local function copyAtlas(source, target)
    if source ~= nil and getHasShaderParameter(source, atlasParameter)
            and getHasShaderParameter(target, atlasParameter) then
        local x, y, z, w = getShaderParameter(source, atlasParameter)
        setShaderParameter(target, atlasParameter, x, y, z, w, false)
    end
end

local function showGroup(group, stockName, bodyName, parts, alternateBody)
    local children = {}
    for i = 0, getNumOfChildren(group) - 1 do
        local child = getChildAt(group, i)
        children[getName(child)] = child
    end

    local stock = children[stockName]
    if stock == nil then return end

    local body = bodyName ~= nil and children[bodyName] or nil
    if body == nil and alternateBody ~= nil then body = children[alternateBody] end
    setVisibility(stock, body == nil)
    for name, child in pairs(children) do
        if name:match("^[FMC]_") then
            local show = child == body or parts[name] == true
            setVisibility(child, show)
            if show then copyAtlas(stock, child) end
        end
    end
end

local function applyCow(root, animal, model)
    local male = animal.gender == "male"
    local steer = male and animal.isCastrated
    local body, fallback
    local parts = {}
    if animal.breed == "HIGHLAND" then
        if male then body = "M_highland" end
    elseif animal.breed == "BRAHMAN" or animal.breed == "WATER_BUFFALO" then
        if male then
            body = animal.breed == "BRAHMAN" and "M_brahman" or "M_buffalo"
            parts[body .. "_groin"] = true
            parts[body .. "_sheath"] = true
            parts[body .. "Calf_sheath"] = true
            parts[body .. "_sack"] = not steer
            parts[body .. "Calf_sack"] = not steer
        end
    elseif animal.breed == "HEREFORD" then
        local sexPrefix = male and "M_" or "F_"
        local steerSuffix = steer and "_steer" or ""
        if model == "models/cow/angus/cattleCalfBaby.i3d" then
            if male then body = "C_M_baby" .. steerSuffix .. "_native" end
        elseif model == "models/cow/angus/cattleCalfStep1.i3d" then
            local stage = animal.age < 9 and "early" or "late"
            body = "C_" .. sexPrefix .. stage .. steerSuffix .. "_normal_native"
        elseif model == "models/cow/angus/cattleAngus.i3d" then
            fallback = sexPrefix .. "adult_normal_native"
            body = sexPrefix .. "adult" .. steerSuffix .. "_normal_native"
            if not male then parts["F_udder_adult_" .. (animal.isLactating and "lactating" or "dry")] = true end
        end
        if male and body ~= nil then
            parts[body .. "_groin"] = true
            parts[body .. "_sack"] = true
            parts[body .. "_sheath"] = true
        end
    else
        return
    end

    I3DUtil.iterateRecursively(root, function(node)
        local stock = stockBodies[getName(node)]
        if stock ~= nil then showGroup(node, stock, body, parts, fallback) end
    end)
end

local function applySheep(root, animal)
    local coat
    local ramParts = {}
    I3DUtil.iterateRecursively(root, function(node)
        local name = getName(node)
        if name == "sheepEweBody" and coat == nil then coat = node end
        if name == "ramParts" then ramParts[#ramParts + 1] = node end
    end)

    local show = animal.gender == "male" and not animal.isCastrated
    for _, part in ipairs(ramParts) do
        setVisibility(part, show)
        if show then copyAtlas(coat, part) end
    end
end

local function applyVisual(visual)
    if visual == nil or visual.nodes == nil or visual.animal == nil then return end
    local root, animal = visual.nodes.root, visual.animal
    if root == nil or root == 0 or g_currentMission == nil then return end
    local entry = g_currentMission.animalSystem:getVisualByAge(animal.subTypeIndex, animal.age, animal)
    local filename = entry ~= nil and entry.visualAnimal ~= nil and entry.visualAnimal.filename or ""
    if filename:sub(1, #packAssets) ~= packAssets then return end
    local source, member = filename:sub(#packAssets + 1):match("^([^/]+)/(.+)$")
    if source == "FS25_CowBreedsRLRM" then applyCow(root, animal, member) end
    if source == "FS25_SheepBreedsRLRM" then applySheep(root, animal) end
end

local function refreshPen(placeable)
    if placeable == nil or placeable.getClusterSystem == nil then return end
    local clusters = placeable:getClusterSystem()
    if clusters == nil then return end
    for _, animal in ipairs(clusters.animals) do applyVisual(animal.visualAnimal) end
end

local listener = {}

function listener:install()
    if self.installed then return end
    local rlrm = FS25_RealisticLivestockRM
    if rlrm == nil or rlrm.VisualAnimal == nil then return end
    rlrm.VisualAnimal.load = Utils.appendedFunction(rlrm.VisualAnimal.load, applyVisual)
    local castrate = rlrm.AnimalCastrateEvent
    if castrate ~= nil then
        castrate.sendEvent = Utils.appendedFunction(castrate.sendEvent, function(_, animal)
            if animal ~= nil then applyVisual(animal.visualAnimal) end
        end)
        castrate.run = Utils.appendedFunction(castrate.run, function(event) refreshPen(event.object) end)
    end
    self.installed = true
end

function listener:loadMap()
    self:install()
    local husbandry = g_currentMission.husbandrySystem
    if husbandry ~= nil then
        for _, placeable in ipairs(husbandry.placeables) do refreshPen(placeable) end
    end
end

listener:install()
addModEventListener(listener)
