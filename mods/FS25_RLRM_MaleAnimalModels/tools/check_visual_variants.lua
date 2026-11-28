local recorded
g_currentModDirectory = "/pack/"
function addModEventListener(listener) recorded = listener end
function getName(node) return node.name end
function getNumOfChildren(node) return #node.children end
function getChildAt(node, index) return node.children[index + 1] end
function setVisibility(node, visible) node.visible = visible end
function getHasShaderParameter() return true end
function getShaderParameter(node) return table.unpack(node.atlas) end
function setShaderParameter(node, _, x, y, z, w) node.atlas = {x, y, z, w} end
I3DUtil = {}
function I3DUtil.iterateRecursively(node, visit)
    visit(node)
    for _, child in ipairs(node.children) do I3DUtil.iterateRecursively(child, visit) end
end
Utils = {}
function Utils.appendedFunction(first, second)
    return function(...)
        local result = first(...)
        second(...)
        return result
    end
end

local loads = 0
local filename
FS25_RealisticLivestockRM = {
    VisualAnimal = { load = function() loads = loads + 1 end },
    AnimalCastrateEvent = {
        sendEvent = function() end,
        run = function(event) event.testAnimal.isCastrated = true end
    }
}
g_currentMission = {animalSystem = {getVisualByAge = function() return {visualAnimal = {filename = filename}} end}}
local script = assert(loadfile(arg[1]))
script()

local function node(name, children)
    return {name = name, children = children or {}, atlas = {0.25, 0.25, 0.5, 0.25}}
end
local function animal(breed, gender, root)
    local a = {breed = breed, gender = gender, age = 18, isCastrated = false}
    a.visualAnimal = {animal = a, nodes = {root = root}}
    return a
end

local cowStock, cowMale, cowFemale = node("body"), node("M_adult_normal_native"), node("F_adult_normal_native")
local cowParts, cowSteer = node("M_adult_normal_native_sack"), node("M_adult_steer_normal_native")
local other = node("monitor")
local cowRoot = node("root", {node("LOD0", {cowStock, cowMale, cowFemale, cowSteer, cowParts, other})})
local cow = animal("HEREFORD", "male", cowRoot)
filename = "/other/assets/FS25_CowBreedsRLRM/models/cow/angus/cattleAngus.i3d"
FS25_RealisticLivestockRM.VisualAnimal.load(cow.visualAnimal)
assert(cowMale.visible == nil)
filename = "/pack/assets/FS25_CowBreedsRLRM/models/cow/angus/cattleAngus.i3d"
FS25_RealisticLivestockRM.VisualAnimal.load(cow.visualAnimal)
assert(cowMale.visible and cowParts.visible and not cowFemale.visible and not cowStock.visible)
assert(other.visible == nil and not cow.isCastrated)
cow.isCastrated = true
FS25_RealisticLivestockRM.AnimalCastrateEvent.sendEvent({}, cow)
assert(cowSteer.visible and not cowMale.visible and not cowParts.visible)

local coat, ramParts = node("sheepEweBody"), node("ramParts")
coat.atlas = {0.25, 0.25, 0.25, 0.75}
local ram = animal("BLACK_WELSH", "male", node("root", {coat, ramParts}))
filename = "/pack/assets/FS25_SheepBreedsRLRM/models/sheep/sheepEwe.i3d"
FS25_RealisticLivestockRM.VisualAnimal.load(ram.visualAnimal)
assert(ramParts.visible and ramParts.atlas[4] == 0.75)
local pen = {getClusterSystem = function() return {animals = {ram}} end}
FS25_RealisticLivestockRM.AnimalCastrateEvent.run({object = pen, testAnimal = ram})
assert(not ramParts.visible and ram.isCastrated)

assert(loads == 3 and recorded ~= nil)
print("Lua visual hooks: isolated path, Hereford male/steer, sheep ram/castration and shader atlas passed")
