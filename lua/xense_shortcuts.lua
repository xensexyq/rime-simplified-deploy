-- Keep the first pinyin candidate. A following uniquifier merges duplicates.
local M = {}

function M.init(env)
    -- Keep the owning schema alive while querying its config.
    env.terms = Schema("xense_common_phrases")
end

function M.func(input, env)
    local context = env.engine.context
    local code = context.input
    local first = true
    for cand in input:iter() do
        local suggest = first and cand.start == 0 and code:match("^[a-z]+$")
        first = false
        yield(cand)
        if suggest then
            local config = env.terms.config
            -- Three-letter initials can be buried under frequent pinyin matches.
            if #code == 3 and not context:get_option("traditionalization") then
                local phrase = config:get_string("initials/" .. code)
                if phrase and phrase ~= cand.text then
                    yield(Candidate("xense_phrase", 0, #code, phrase, ""))
                end
            end
            local word = config:get_string("english/" .. code)
            if word and word ~= cand.text then
                yield(Candidate("xense_english", 0, #code, word, ""))
            end
        end
    end
end

return M
