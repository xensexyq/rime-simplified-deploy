-- Share one LevelDB handle across Rime sessions in this process.
local M = {}
local choices

local function learning_enabled(ctx)
    return choices and not ctx:get_option("incognito_mode") and not ctx:get_option("ascii_mode")
end

local function remember(ctx)
    if not learning_enabled(ctx) then return end
    local code, cand = ctx.input, ctx:get_selected_candidate()
    if not code:match("^[a-z]+$") or not cand or cand.start ~= 0
        or cand._end ~= #code or cand.text ~= ctx:get_commit_text() then return end

    local kind = cand:get_genuine().type
    local previous = choices:fetch(code)
    if previous == cand.text then return end
    -- Only remember an actual alternative, never the untouched first result.
    if ctx.composition:back().selected_index > 0 and
        (kind == "xense_english" or kind == "xense_phrase" or kind == "table"
         or (kind == "completion" and cand.text:match("^[a-zA-Z]"))) then
        choices:update(code, cand.text)
    elseif previous then
        choices:erase(code)
    end
end

function M.init(env)
    -- Keep the owning schema alive while querying its config.
    env.terms = Schema("xense_common_phrases")
    if not choices and LevelDb then
        local db = LevelDb("xense_local/choices")
        if db:open() then choices = db end
    end
    env.connection = env.engine.context.commit_notifier:connect(remember)
end

function M.fini(env)
    env.connection:disconnect()
end

function M.func(input, env)
    local context = env.engine.context
    local code = context.input
    local first = true
    local preferred, pending

    -- Reorder only existing candidates. Bound lookahead if a term disappears.
    local function flush()
        if pending then
            for _, item in ipairs(pending) do yield(item) end
            pending = nil
        end
        preferred = nil
    end

    local function emit(cand)
        if not preferred then
            yield(cand)
        elseif cand.text == preferred and cand._end == #code then
            yield(cand)
            flush()
        else
            pending[#pending + 1] = cand
            if #pending == 64 then flush() end
        end
    end

    for cand in input:iter() do
        local suggest = first and cand.start == 0 and code:match("^[a-z]+$")
        first = false
        if suggest and learning_enabled(context) then
            preferred = choices:fetch(code)
            if preferred then pending = {} end
        end
        emit(cand)
        if suggest then
            local config = env.terms.config
            if #code == 3 and not context:get_option("traditionalization") then
                local phrase = config:get_string("initials/" .. code)
                if phrase and phrase ~= cand.text then
                    emit(Candidate("xense_phrase", 0, #code, phrase, ""))
                end
            end
            local word = config:get_string("english/" .. code)
            if word and word ~= cand.text then
                emit(Candidate("xense_english", 0, #code, word, ""))
            end
        end
    end
    flush()
end

return M
