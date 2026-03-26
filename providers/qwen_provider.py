import asyncio
from transformers import AutoModelForCausalLM, AutoTokenizer

from utils.config import settings
from utils.logger import get_logger

logger = get_logger()

class QwenProvider:
    """

    """

    def __init__(self, model, tokenizer):
        """

        :param model:
        :param tokenizer:
        """
        self.model = model
        self.tokenizer = tokenizer

    @classmethod
    async def create(cls):
        logger.info("Loading Qwen model weights...")
        model = await asyncio.to_thread(
            AutoModelForCausalLM.from_pretrained,
            settings.llm,
            torch_dtype='auto',
            device_map='auto'
        )
        logger.info("Loading Qwen tokenizer...")
        tokenizer = await asyncio.to_thread(
            AutoTokenizer.from_pretrained,
            settings.llm
        )
        logger.info("Qwen ready!")
        return cls(model, tokenizer)

    def _run(self, query: str) -> str:
        """

        :param query:
        :return:
        """
        messages = [
            {"role": "system", "content": "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."},
            {"role": "user", "content": query}
        ]

        text = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)

        generated_ids = self.model.generate(
            **model_inputs,
            max_new_tokens=512
        )

        generated_ids = [
            output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
        ]

        return self.tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]

    async def generate(self, query) -> str:
        """

        :param query:
        :return:
        """
        try:
            response = await asyncio.to_thread(self._run,query)
            return response
        except Exception as e:
            logger.error(f"Qwen model is not able to generate response due to: {e}")
            raise RuntimeError(f"Qwen model is not able to generate response")


